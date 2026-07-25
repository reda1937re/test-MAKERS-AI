from .prompts import SYSTEM_PROMPT, build_context
from .llm import complete

REPORT_INSTRUCTION = """\
Rédige le rapport de synthèse opérationnel pour la période {start} au {end}, \
couvrant les 6 sites. Structure attendue (utilise ces titres) :

## Résumé exécutif
3-4 phrases : l'essentiel à retenir, y compris toute alerte active.

## Rendement et qualité par site
Un tour d'horizon des 6 sites (tendance de rendement, taux de rejet), en \
mettant en avant ce qui sort de l'ordinaire.

## Diagnostic : la ou les anomalies principales
Pour l'anomalie la plus nette (et une deuxième si pertinente), explique CE \
QUI a changé, DEPUIS QUAND, et POURQUOI (en t'appuyant sur les notes — \
ticket de maintenance, note d'agronome, date précise).

## Alerte seuil qualité
Indique explicitement quel(s) site(s) dépassent actuellement le seuil SOP \
de 15% de rejet glissant sur 7 jours, et depuis quand.

## Comparatif
Compare au moins un site à une référence pertinente (même culture, ou sa \
propre période antérieure).

## Priorités d'action
Une liste ordonnée (1, 2, 3...) de ce qu'il faut corriger en premier, avec \
une justification d'une ligne pour chaque point (impact et/ou urgence).

Consignes de forme : français, ton professionnel mais accessible, pas de \
tableau brut de chiffres non expliqués — chaque chiffre cité doit être \
interprété en une phrase.
"""


def generate_report(metrics: dict, notes: dict) -> str:
    context = build_context(metrics, notes)
    instruction = REPORT_INSTRUCTION.format(**metrics["period"])
    user_msg = f"{context}\n\n---\n\nTÂCHE :\n{instruction}"
    return complete(system=SYSTEM_PROMPT, user=user_msg, max_tokens=3000)
