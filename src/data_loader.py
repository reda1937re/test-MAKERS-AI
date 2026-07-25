"""
Chargement des données structurées (CSV) et non structurées (notes/) de Verdalia Growers.
Aucune logique métier ici : uniquement lecture + typage propre.
"""
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_sites() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "sites.csv")


def load_production_logs() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "production_logs.csv", parse_dates=["date"])


def load_quality_inspections() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "quality_inspections.csv", parse_dates=["date"])
    df["rejection_rate"] = df["rejected_kg"] / df["inspected_kg"]
    return df


def load_shipments() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "shipments.csv", parse_dates=["date"])


def load_notes() -> dict:
    """
    Charge les 4 notes non structurées telles quelles (texte brut).
    Corpus volontairement chargé en intégralité plutôt qu'indexé/retrieved :
    voir README.md, section 'Structuré vs non structuré' pour la justification.
    """
    notes_dir = DATA_DIR / "notes"
    notes = {}
    for f in sorted(notes_dir.glob("*.md")):
        notes[f.stem] = f.read_text(encoding="utf-8")
    return notes


def load_all() -> dict:
    return {
        "sites": load_sites(),
        "production": load_production_logs(),
        "quality": load_quality_inspections(),
        "shipments": load_shipments(),
        "notes": load_notes(),
    }
