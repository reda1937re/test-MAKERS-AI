# Verdalia Growers — Insights automatisés

Pipeline qui transforme les données brutes (rendement, qualité, expéditions,
notes de terrain) en rapport de synthèse et réponses ad hoc en langage
naturel, pour un·e responsable des opérations non technique.

## Comment lancer

```bash
pip install -r requirements.txt
export GOOGLE_API_KEY=AIza...        # clé gratuite : https://aistudio.google.com/apikey
python -m src.main
```

Produit dans `outputs/` :
- `metrics_snapshot.json` — tous les chiffres calculés (déterministe, sans LLM)
- `report.md` — rapport de synthèse en langage naturel
- `qa_transcripts.md` — 5 questions/réponses ad hoc
- `grounding_report.md` — vérification automatique que les chiffres cités
  dans les deux fichiers ci-dessus tracent bien vers `metrics_snapshot.json`

Sans clé API, `python -m src.main` s'arrête proprement à l'étape LLM avec un
message d'erreur explicite — les étapes de calcul (chargement, métriques,
détection d'anomalies) tournent et s'exportent quand même.

Les exemples de sorties fournis dans `outputs/` ont été produits en exécutant
le prompt exact du pipeline (system prompt + `METRICS_JSON` +
`data/notes/*.md`) contre Claude, faute de clé API disponible dans
l'environnement où ce test a été préparé — le code est câblé pour un appel
API réel et reproductible avec votre propre clé.

## Architecture

```
src/
 data_loader.py   # lecture CSV + notes, aucune logique métier
 metrics.py       # calculs déterministes (KPI, règle SOP, comparatifs)
 anomaly.py        # détection d'anomalies générique + appariement aux notes
 prompts.py        # system prompt d'ancrage strict + contexte
 llm.py             # appel API Gemini nu (Google AI Studio, offre gratuite)
 report.py          # génère le rapport de synthèse
 qa.py               # répond aux questions ad hoc
 verify.py           # vérificateur d'ancrage post-génération
 main.py             # orchestrateur CLI
```

### Principe central : séparer le calcul de la narration

Tout chiffre qui apparaît dans une sortie doit être calculable et vérifiable
depuis `metrics.py`/`anomaly.py` (pandas pur). Le LLM ne voit jamais les CSV
bruts : il ne reçoit que le JSON déjà calculé + le texte intégral des notes,
et son system prompt lui interdit explicitement d'inventer un chiffre absent
de ce JSON. C'est le critère d'évaluation n°1 du brief ("ancrage, pas
d'hallucination"), donc l'architecture entière est construite autour de ça
plutôt que d'être ajoutée après coup.

### Structuré vs non structuré : pourquoi pas de RAG vectoriel

Le corpus de notes fait ~9 Ko sur 4 fichiers. L'indexer/vectoriser aurait
ajouté un risque (mauvais chunk récupéré, contexte tronqué) sans aucun
bénéfice de coût ou de latence à cette échelle. Le texte intégral des notes
est donc injecté tel quel dans le prompt. Ce choix ne tiendrait plus au-delà
de quelques dizaines de documents — voir "si j'avais eu plus de temps".

### Pas de framework agent

Un seul type d'appel (texte + contexte in, texte out, sans tool-calling ni
étapes multiples) : LangChain/LlamaIndex n'auraient fait qu'ajouter une
dépendance et une surface d'erreur sans capacité supplémentaire utile ici.

### Détection d'anomalies générique (pas de règles câblées par site)

`anomaly.py` ne connaît rien de GH-2, FARM-1 ou PACK-1 à l'avance. Pour
chaque site x métrique (rendement, taux de rejet, retards d'expédition), il
calcule une moyenne glissante sur 7 jours et la compare à une **baseline
locale** (moyenne/écart-type des 21 jours précédents, décalée pour ne pas
s'auto-polluer). Les événements dont l'écart dépasse un seuil (|z| ≥ 3) sont
retenus comme anomalies candidates, classés par intensité.

Choix technique important : une baseline **locale et glissante** plutôt
qu'un z-score sur la moyenne globale du site ou sur des semaines civiles.
Sur ce jeu de données, le rendement de chaque site a une tendance de fond
haussière sur 90 jours ; avec une baseline globale, cette tendance gonfle
l'écart-type et dilue ou masque des chocs courts et concentrés (la chute de
rendement de FARM-1 pendant la canicule, par exemple, ne ressortait pas
avec un binning en semaines civiles classiques — l'épisode chevauche deux
semaines et se retrouvait coupé en deux signaux plus faibles). Un z-score
glissant à baseline locale n'a pas ce problème et fait ressortir la
canicule avec un score extrême (z ≈ -20), sans ambiguïté.

Une fois une anomalie détectée (site, métrique, fenêtre de dates), le
pipeline découpe les notes en entrées datées (regex sur les blocs commençant
par une date ou un numéro de ticket) et ne retient, comme preuve, que les
entrées dont la date tombe dans la fenêtre ± 7 jours et qui mentionnent le
site concerné. C'est un matching par proximité temporelle, pas une recherche
sémantique — largement suffisant sur ce corpus, mais qui ne généraliserait
pas à un corpus de notes plus grand ou moins bien daté (voir plus bas).

### Vérificateur d'ancrage (`verify.py`)

Après génération, on extrait tous les nombres du texte produit par le LLM et
on vérifie que chacun est proche (tolérance 5%) d'une valeur présente quelque
part dans `metrics_snapshot.json`. Les nombres non retrouvés sont remontés
dans `grounding_report.md` comme avertissement à vérifier manuellement — ce
n'est pas un correcteur automatique ni une preuve formelle, juste un filet
de sécurité best-effort qui a d'ailleurs révélé une vraie incohérence pendant
le développement (voir plus bas).

## Hypothèses et arbitrages clés

- **Seuil SOP (15% de rejet glissant sur 7 jours)** implémenté à l'identique
  du texte de la SOP — calcul déterministe, pas de marge d'interprétation.
- **Seuil de détection d'anomalie générique fixé à |z| ≥ 3** et fenêtre de 7
  jours / baseline de 21 jours : réglages choisis pour un historique de 90
  jours ; à ajuster si l'horizon de données change significativement.
- **"Anomalie la plus nette"** : on retient jusqu'à 4 événements plutôt qu'un
  seul, car sur ce dataset deux anomalies distinctes (rendement ET qualité
  de GH-2) partagent la même cause probable — les exclure aurait caché un
  vrai signal, mais le rapport le signale explicitement comme "à confirmer"
  plutôt que comme un fait établi, faute de lien causal explicite dans les
  notes entre pompe et volume récolté (seulement entre pompe et qualité).
- **Comparatif GH-1 vs GH-2** choisi car même culture (tomate) et conditions
  climatiques quasi identiques sur la période — élimine ces deux variables
  et isole la cause "équipement" par élimination.
- Les 5 questions ad hoc fournies dans le brief ont été utilisées telles
  quelles plutôt que remplacées : elles couvrent déjà les 5 types d'insights
  demandés sans redondance.

## Si j'avais eu plus de temps

- **Recherche sémantique sur les notes** : le matching notes↔anomalie par
  proximité de date fonctionne bien sur ce corpus (petit, bien daté), mais
  ne généraliserait pas à un corpus plus grand ou à des notes mal datées. Un
  vrai retrieval par embeddings serait la prochaine étape naturelle.
- **Vérificateur d'ancrage plus robuste** : `verify.py` confond aujourd'hui
  les dates écrites en prose ("le 9 avril") avec des valeurs numériques à
  vérifier, ce qui génère un faux positif systématique par date mentionnée
  (voir `grounding_report.md`). Une passe de reconnaissance de dates en
  langage naturel réduirait ce bruit. Plus largement, un vérificateur qui
  comprendrait les unités et le sens (pas seulement la valeur numérique)
  serait beaucoup plus fiable qu'un simple matching de nombres.
- **Lien causal rendement/qualité à GH-2** : le rapport signale un possible
  second effet du problème de pompe sur le rendement de GH-2, mais les
  notes ne le confirment pas explicitement — un vrai outil de production
  devrait soit demander confirmation à l'agronome, soit exposer clairement
  ce niveau d'incertitude dans l'interface (pas seulement dans le texte).
- **Tests automatisés** : le pipeline a été validé manuellement pas à pas
  pendant le développement (voir les commandes de vérification dans
  l'historique), mais il manque une suite de tests unitaires sur
  `metrics.py`/`anomaly.py` pour garantir la non-régression si le dataset
  ou les seuils changent.
- **Coût/latence LLM** : `report.py` et `qa.py` font un appel indépendant par
  question. Pour un usage à volume plus élevé, batcher les questions ou
  cacher le contexte (context caching, disponible côté Gemini aussi) réduirait le coût
  et la latence sans changer le comportement.
- **Interface** : aujourd'hui uniquement CLI + fichiers markdown/JSON. Un
  minimum de queryable interface (endpoint simple ou notebook interactif)
  rapprocherait l'outil de l'usage "quasi temps réel" visé par le brief.
#   t e s t - M A K E R S - A I  
 