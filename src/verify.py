"""
Vérificateur d'ancrage post-génération.

Le LLM ne devrait jamais citer un chiffre absent de METRICS_JSON. Ce module
ne le garantit pas à 100% (un texte peut légitimement dériver un chiffre,
ex. "un facteur 10" à partir de deux valeurs sources), mais il donne un
filet de sécurité best-effort : on extrait tous les nombres du texte généré
et on vérifie que chacun est raisonnablement proche d'une valeur présente
quelque part dans METRICS_JSON. Tout nombre qui ne matche rien est remonté
comme AVERTISSEMENT pour relecture humaine — ce n'est pas bloquant, et ce
n'est pas un correcteur automatique.

Limites assumées (voir README) :
- Ne comprend pas les unités ni le sens (un simple "6" dans une phrase sur
  autre chose peut matcher un "6" fortuit dans les métriques).
- Ne détecte pas les erreurs qualitatives (mauvaise attribution site/date).
- Tolérance d'arrondi fixe (ROUND_TOLERANCE) plutôt qu'adaptative.
C'est un filet, pas une preuve formelle d'exactitude.
"""
from __future__ import annotations
import re

ROUND_TOLERANCE = 0.05  # tolérance relative (5%) pour absorber les arrondis


def _flatten_numbers(obj) -> set[float]:
    numbers = set()

    def walk(o):
        if isinstance(o, bool):
            return
        if isinstance(o, (int, float)):
            numbers.add(round(float(o), 2))
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            for m in re.findall(r"-?\d+(?:\.\d+)?", o):
                numbers.add(round(float(m), 2))

    walk(obj)
    return numbers


# Nombre français : "32,8" ou "1 148" ou "19,07" -- on normalise virgule -> point
# et on retire les espaces insécables utilisés comme séparateur de milliers.
_FR_NUMBER_RE = re.compile(r"-?\d[\d\s\u00a0]*(?:,\d+)?")


def _extract_numbers_from_text(text: str) -> list[float]:
    out = []
    for raw in _FR_NUMBER_RE.findall(text):
        cleaned = raw.replace("\u00a0", "").replace(" ", "").replace(",", ".")
        try:
            val = float(cleaned)
        except ValueError:
            continue
        # on ignore les très petits entiers (1, 2, 3...) : trop souvent des
        # numéros de liste ("1.", "2.") ou des mots comme "7 jours", "24h",
        # qui génèrent du bruit sans valeur de vérification.
        if abs(val) < 4:
            continue
        out.append(val)
    return out


def _closest_match(value: float, known: set[float]) -> tuple[bool, float | None]:
    for k in known:
        if k == 0:
            continue
        if abs(value - k) <= ROUND_TOLERANCE * max(abs(k), 1):
            return True, k
    return False, None


def check_grounding(generated_text: str, metrics: dict) -> dict:
    known_numbers = _flatten_numbers(metrics)
    found = _extract_numbers_from_text(generated_text)

    matched, unmatched = [], []
    for v in found:
        ok, ref = _closest_match(v, known_numbers)
        (matched if ok else unmatched).append(v)

    unmatched = sorted(set(unmatched))
    return {
        "n_numbers_found": len(found),
        "n_matched": len(matched),
        "n_unmatched": len(unmatched),
        "unmatched_numbers": unmatched,
        "status": "OK" if not unmatched else "A_VERIFIER",
    }


def format_grounding_report(check: dict) -> str:
    lines = [
        f"Chiffres détectés dans le texte : {check['n_numbers_found']}",
        f"  - ancrés dans metrics_snapshot.json : {check['n_matched']}",
        f"  - non retrouvés (à vérifier manuellement) : {check['n_unmatched']}",
    ]
    if check["unmatched_numbers"]:
        lines.append(f"  Valeurs suspectes : {check['unmatched_numbers']}")
    lines.append(f"Statut : {check['status']}")
    return "\n".join(lines)
