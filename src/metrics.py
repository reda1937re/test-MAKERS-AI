"""
Moteur de calcul déterministe. AUCUN appel LLM ici.

Principe : tout chiffre qui apparaîtra dans le rapport ou une réponse doit
être calculable et vérifiable depuis ce module (ou depuis anomaly.py). Le
LLM ne voit jamais les CSV bruts ; il ne voit que la sortie JSON de
`compute_all_metrics()`, ce qui élimine le risque qu'il invente un chiffre
plausible mais faux.
"""
from __future__ import annotations
import pandas as pd
import numpy as np

from .anomaly import detect_anomalies_with_evidence

REJECTION_THRESHOLD = 0.15  # règle SOP : seuil d'escalade sur 7 jours glissants


# ---------------------------------------------------------------------------
# 1. DESCRIPTIF — synthèse KPI par site
# ---------------------------------------------------------------------------
def site_descriptive_summary(prod: pd.DataFrame, qual: pd.DataFrame, sites: pd.DataFrame, ship: pd.DataFrame = None) -> list[dict]:
    out = []
    period_start, period_end = prod.date.min(), prod.date.max()
    midpoint = period_start + (period_end - period_start) / 2

    for _, site in sites.iterrows():
        sid = site.site_id
        crop = site.primary_crop if pd.notna(site.primary_crop) else None
        row = {"site_id": sid, "name": site["name"], "type": site.type, "primary_crop": crop}

        p = prod[prod.site_id == sid]
        if len(p):
            first_half = p[p.date < midpoint]["yield_kg"].mean()
            second_half = p[p.date >= midpoint]["yield_kg"].mean()
            trend_pct = (second_half / first_half - 1) * 100 if first_half else None
            row.update({
                "total_yield_kg": round(p.yield_kg.sum(), 1),
                "avg_daily_yield_kg": round(p.yield_kg.mean(), 1),
                "yield_trend_pct_2nd_half_vs_1st": round(trend_pct, 1) if trend_pct is not None else None,
                "avg_temp_c": round(p.avg_temp_c.mean(), 1),
                "avg_humidity_pct": round(p.avg_humidity_pct.mean(), 1),
            })

        q = qual[qual.site_id == sid]
        if len(q):
            row.update({
                "overall_rejection_rate_pct": round(q.rejected_kg.sum() / q.inspected_kg.sum() * 100, 2),
                "n_batches_inspected": int(len(q)),
                "total_inspected_kg": round(q.inspected_kg.sum(), 1),
                "total_rejected_kg": round(q.rejected_kg.sum(), 1),
                "top_rejection_reasons": (
                    q[q.rejection_reason != "none"]
                    .groupby("rejection_reason")["rejected_kg"].sum()
                    .sort_values(ascending=False).head(3).round(1).to_dict()
                ),
            })

        if sid == "PACK-1" and ship is not None:
            row.update({
                "total_shipments": int(len(ship)),
                "delayed_pct": round((ship.status == "delayed").mean() * 100, 1),
            })
        out.append(row)
    return out


# ---------------------------------------------------------------------------
# 2. ALERTE À SEUIL — règle SOP : rejet glissant 7j > 15%
# ---------------------------------------------------------------------------
def threshold_alerts(qual: pd.DataFrame) -> list[dict]:
    daily = qual.groupby(["site_id", "date"]).agg(
        inspected=("inspected_kg", "sum"), rejected=("rejected_kg", "sum")
    ).reset_index()

    results = []
    for sid, d in daily.groupby("site_id"):
        d = d.set_index("date").sort_index()
        full_idx = pd.date_range(d.index.min(), d.index.max(), freq="D")
        d = d.reindex(full_idx, fill_value=0)
        roll_insp = d["inspected"].rolling(7, min_periods=1).sum()
        roll_rej = d["rejected"].rolling(7, min_periods=1).sum()
        roll_rate = roll_rej / roll_insp
        breach = roll_rate > REJECTION_THRESHOLD

        entry = {
            "site_id": sid,
            "currently_breaching": bool(breach.iloc[-1]),
            "current_7d_rejection_rate_pct": round(roll_rate.iloc[-1] * 100, 1),
            "max_7d_rejection_rate_pct": round(roll_rate.max() * 100, 1),
        }
        if breach.any():
            first_breach = breach[breach].index.min()
            entry["first_breach_date"] = str(first_breach.date())
            entry["days_breaching"] = int(breach.sum())
        results.append(entry)
    return sorted(results, key=lambda r: -r["current_7d_rejection_rate_pct"])


# ---------------------------------------------------------------------------
# 3. DIAGNOSTIC — voir anomaly.py : détection générique (z-score + fenêtre
# glissante) avec appariement automatique aux notes par proximité de date.
# Aucune anomalie n'est câblée en dur ici.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
def comparative_same_crop(qual: pd.DataFrame, prod: pd.DataFrame) -> dict:
    """GH-1 vs GH-2 : même culture (Tomato), avant/après rupture du 2026-05-03."""
    out = {}
    for label, window in [
        ("before_2026-05-03", qual.date < "2026-05-03"),
        ("after_2026-05-03", qual.date >= "2026-05-03"),
        ("full_period", qual.date.notna()),
    ]:
        sub = qual[window]
        out[label] = {}
        for sid in ["GH-1", "GH-2"]:
            d = sub[sub.site_id == sid]
            if len(d):
                out[label][sid] = round(d.rejected_kg.sum() / d.inspected_kg.sum() * 100, 2)
    return out


def shipment_delay_by_destination(ship: pd.DataFrame) -> list[dict]:
    out = []
    for dest, d in ship.groupby("destination"):
        delayed = d[d.status == "delayed"]
        out.append({
            "destination": dest,
            "n_shipments": int(len(d)),
            "delayed_pct": round(len(delayed) / len(d) * 100, 1),
            "avg_delay_days_when_delayed": round(delayed.delay_days.mean(), 1) if len(delayed) else 0,
        })
    return sorted(out, key=lambda r: -r["delayed_pct"])


def shipment_weekly_pattern(ship: pd.DataFrame) -> list[dict]:
    ship = ship.copy()
    ship["week_start"] = ship.date.dt.to_period("W").apply(lambda p: str(p.start_time.date()))
    g = ship.groupby("week_start").apply(
        lambda d: pd.Series({
            "n_shipments": len(d),
            "n_delayed": (d.status == "delayed").sum(),
            "delayed_pct": round((d.status == "delayed").mean() * 100, 1),
        })
    ).reset_index()
    return g.to_dict("records")


# ---------------------------------------------------------------------------
# TOP LEVEL
# ---------------------------------------------------------------------------
def compute_all_metrics(data: dict) -> dict:
    prod, qual, ship, sites, notes = (
        data["production"], data["quality"], data["shipments"], data["sites"], data["notes"]
    )
    return {
        "period": {"start": str(prod.date.min().date()), "end": str(prod.date.max().date())},
        "descriptive_by_site": site_descriptive_summary(prod, qual, sites, ship),
        "threshold_alerts": threshold_alerts(qual),
        "threshold_rule_pct": REJECTION_THRESHOLD * 100,
        "diagnostic_candidates": detect_anomalies_with_evidence(prod, qual, ship, notes),
        "comparative_gh1_vs_gh2_tomato": comparative_same_crop(qual, prod),
        "shipment_delay_by_destination": shipment_delay_by_destination(ship),
        "shipment_weekly_pattern": shipment_weekly_pattern(ship),
        "shipment_overall": {
            "total_shipments": int(len(ship)),
            "delayed_pct": round((ship.status == "delayed").mean() * 100, 1),
        },
    }
