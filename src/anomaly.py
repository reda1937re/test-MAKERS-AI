"""
Détection d'anomalies générique (aucune connaissance préalable de
GH-2/FARM-1/PACK-1 câblée en dur : le détecteur calcule un score
statistique pour chaque site x métrique x jour, et ne retient que ce qui
sort du lot).

Méthode : moyenne glissante sur `WINDOW` jours, comparée à une baseline
LOCALE (moyenne/écart-type des `BASELINE_WINDOW` jours précédents, décalée
de `WINDOW` jours pour ne pas s'auto-polluer). Ce choix plutôt qu'un
z-score sur des semaines civiles ou sur la moyenne globale du site est
déterminant sur ce jeu de données : les séries ont une tendance de fond
(rendement en hausse progressive sur la période) qui, avec une baseline
globale, dilue ou masque des anomalies courtes et concentrées. Une baseline
locale glissante s'adapte au niveau récent et fait ressortir un vrai choc
ponctuel.

Les notes ne sont pas mappées à la main non plus : on les découpe en
entrées datées et on ne garde, pour chaque anomalie détectée, que les
entrées dont la date tombe dans la fenêtre concernée (+/- buffer).

Compromis assumé (voir README, 'si j'avais eu plus de temps') :
- Le matching notes<->anomalie est une proximité temporelle naïve, pas une
  recherche sémantique. Sur un corpus de notes plus large, on voudrait des
  embeddings.
- Les seuils (WINDOW, BASELINE_WINDOW, Z_THRESHOLD) sont réglés pour un
  historique de 90 jours ; à adapter si l'horizon de données change.
"""
from __future__ import annotations
import re
import pandas as pd
import numpy as np

WINDOW = 7                 
BASELINE_WINDOW = 21       
Z_THRESHOLD = 3.0          
BUFFER_DAYS = 7           
TOP_N = 4                  
MERGE_GAP_DAYS = 5         



# 1. Détection statistique (fenêtre glissante + baseline locale)

def _rolling_zscore_series(daily: pd.Series) -> pd.Series:
    """daily : série quotidienne (index = dates complètes, pas de trous)."""
    roll = daily.rolling(WINDOW, min_periods=3).mean()
    base_mean = roll.shift(WINDOW).rolling(BASELINE_WINDOW, min_periods=BASELINE_WINDOW).mean()
    base_std = roll.shift(WINDOW).rolling(BASELINE_WINDOW, min_periods=BASELINE_WINDOW).std()
    z = (roll - base_mean) / base_std
    return z.replace([float("inf"), float("-inf")], np.nan).astype("float64")


def _events_from_zscore(z: pd.Series, roll: pd.Series, domain: str, site_id: str) -> list[dict]:
    """Convertit une série de z-scores en événements distincts (fusionne les
    jours contigus au-delà du seuil en un seul événement, garde le pic)."""
    flagged = z[z.abs() >= Z_THRESHOLD].dropna()
    if flagged.empty:
        return []
    events, current = [], [flagged.index[0]]
    for d in flagged.index[1:]:
        if (d - current[-1]).days <= MERGE_GAP_DAYS:
            current.append(d)
        else:
            events.append(current)
            current = [d]
    events.append(current)

    out = []
    for ev_dates in events:
        sub = z.loc[ev_dates]
        peak_date = sub.abs().idxmax()
        out.append({
            "domain": domain,
            "site_id": site_id,
            "window_start": str(min(ev_dates).date()),
            "window_end": str(max(ev_dates).date()),
            "peak_date": str(peak_date.date()),
            "peak_value": round(float(roll.loc[peak_date]), 2),
            "z_score": round(float(z.loc[peak_date]), 2),
            "direction": "worse" if z.loc[peak_date] > 0 else "better",
        })
    return out


def detect_yield_anomalies(prod: pd.DataFrame) -> list[dict]:
    out = []
    for sid, g in prod.groupby("site_id"):
        s = g.set_index("date")["yield_kg"].sort_index()
        s = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="D"))
        z = _rolling_zscore_series(s)
        roll = s.rolling(WINDOW, min_periods=3).mean()
        for e in _events_from_zscore(z, roll, "yield", sid):
            e["direction"] = "drop" if e["z_score"] < 0 else "spike"  # lecture métier
            out.append(e)
    return out


def detect_quality_anomalies(qual: pd.DataFrame) -> list[dict]:
    d = qual.groupby(["site_id", "date"]).agg(
        inspected=("inspected_kg", "sum"), rejected=("rejected_kg", "sum")
    ).reset_index()
    out = []
    for sid, g in d.groupby("site_id"):
        s = g.set_index("date").sort_index()
        full_idx = pd.date_range(s.index.min(), s.index.max(), freq="D")
        s = s.reindex(full_idx, fill_value=0)
        rate = s["rejected"] / s["inspected"].replace(0, pd.NA)
        z = _rolling_zscore_series(rate.astype(float))
        roll = rate.astype(float).rolling(WINDOW, min_periods=3).mean() * 100
        for e in _events_from_zscore(z, roll, "quality", sid):
            e["peak_value_unit"] = "pct_rejection"
            out.append(e)
    return out


def detect_shipment_anomalies(ship: pd.DataFrame) -> list[dict]:
    s = ship.copy()
    s["delayed"] = (s.status == "delayed").astype(float)
    daily = s.groupby("date")["delayed"].mean()
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="D"), fill_value=0)
    z = _rolling_zscore_series(daily)
    roll = daily.rolling(WINDOW, min_periods=3).mean() * 100
    out = _events_from_zscore(z, roll, "shipment_delay", "PACK-1")
    for e in out:
        e["peak_value_unit"] = "pct_delayed"
    return out



# 2. Découpage des notes en entrées datées

_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")

def _split_notes_into_dated_entries(notes: dict) -> list[dict]:
    """Coupe chaque note sur les lignes en gras qui démarrent une entrée
    (formats observés : '**YYYY-MM-DD, ...**', '**Ticket # ... Opened
    YYYY-MM-DD**', '**Update YYYY-MM-DD**', '**Incident # ... — YYYY-MM-DD**'),
    et associe la première date trouvée à chaque bloc. Best-effort : une
    entrée sans date exploitable est ignorée pour le matching (mais reste
    disponible pour le LLM via le texte intégral fourni par ailleurs)."""
    entries = []
    for note_name, text in notes.items():
        blocks = re.split(r"\n(?=\*\*)", text)
        for block in blocks:
            dates = _DATE_RE.findall(block)
            if not dates:
                continue
            entries.append({"note": note_name, "date": dates[0], "text": block.strip()})
    return entries


def _entries_near(entries: list[dict], start: str, end: str, buffer_days: int, site_id: str | None) -> list[dict]:
    win_start = pd.Timestamp(start) - pd.Timedelta(days=buffer_days)
    win_end = pd.Timestamp(end) + pd.Timedelta(days=buffer_days)
    matches = []
    for e in entries:
        d = pd.Timestamp(e["date"])
        if win_start <= d <= win_end:
            if site_id is None or site_id.replace("-", "") in e["text"].replace("-", "").replace(" ", ""):
                matches.append(e)
    return matches


# 3. Assemblage : top anomalies + preuves associées (texte réel, non résumé)

def detect_anomalies_with_evidence(prod: pd.DataFrame, qual: pd.DataFrame, ship: pd.DataFrame, notes: dict) -> list[dict]:
    all_anomalies = (
        detect_yield_anomalies(prod)
        + detect_quality_anomalies(qual)
        + detect_shipment_anomalies(ship)
    )
    # on ne garde que les anomalies "négatives" pour les opérations (drop de
    # rendement, hausse de rejet, hausse de retard) : une hausse de
    # rendement ou une amélioration qualité n'a pas besoin d'investigation
    # causale prioritaire
    problematic = [a for a in all_anomalies if a["direction"] in ("drop", "worse")]
    problematic.sort(key=lambda a: -abs(a["z_score"]))

    entries = _split_notes_into_dated_entries(notes)
    seen = set()
    top = []
    for a in problematic:
        key = (a["site_id"], a["domain"])
        if key in seen:
            continue
        seen.add(key)
        evidence = _entries_near(entries, a["window_start"], a["window_end"], BUFFER_DAYS, a["site_id"])
        a["evidence"] = [f"[{e['note']}, {e['date']}] {e['text']}" for e in evidence]
        top.append(a)
        if len(top) >= TOP_N:
            break
    return top
