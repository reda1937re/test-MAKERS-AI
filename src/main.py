"""
Pipeline Verdalia Growers — insights automatisés.

Usage :
    export GOOGLE_API_KEY=AIza...
    python -m src.main

Produit :
    outputs/metrics_snapshot.json   -> tous les chiffres calculés (déterministe)
    outputs/report.md               -> rapport de synthèse (généré par LLM)
    outputs/qa_transcripts.md       -> 5 questions/réponses (générées par LLM)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_loader import load_all
from src.metrics import compute_all_metrics
from src.report import generate_report
from src.qa import answer_question, DEFAULT_QUESTIONS
from src.verify import check_grounding, format_grounding_report

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    print("[1/5] Chargement des données...")
    data = load_all()

    print("[2/5] Calcul des métriques (déterministe, pandas)...")
    metrics = compute_all_metrics(data)
    (OUTPUT_DIR / "metrics_snapshot.json").write_text(
        json.dumps(metrics, indent=2, default=str, ensure_ascii=False), encoding="utf-8"
    )

    print("[3/5] Génération du rapport de synthèse (LLM)...")
    report = generate_report(metrics, data["notes"])
    (OUTPUT_DIR / "report.md").write_text(report, encoding="utf-8")

    print("[4/5] Réponses aux questions ad hoc (LLM)...")
    qa_lines = ["# Questions / Réponses ad hoc — Verdalia Growers\n"]
    all_generated_text = [report]
    for q in DEFAULT_QUESTIONS:
        print(f"    -> {q}")
        a = answer_question(q, metrics, data["notes"])
        qa_lines.append(f"## Q : {q}\n\n{a}\n")
        all_generated_text.append(a)
    (OUTPUT_DIR / "qa_transcripts.md").write_text("\n".join(qa_lines), encoding="utf-8")

    print("[5/5] Vérification d'ancrage (les chiffres cités tracent-ils vers metrics_snapshot.json ?)...")
    grounding_lines = ["# Rapport de vérification d'ancrage\n"]
    check = check_grounding(report, metrics)
    grounding_lines.append(f"## Rapport de synthèse\n\n```\n{format_grounding_report(check)}\n```\n")
    for q, a in zip(DEFAULT_QUESTIONS, all_generated_text[1:]):
        c = check_grounding(a, metrics)
        grounding_lines.append(f"## Q : {q}\n\n```\n{format_grounding_report(c)}\n```\n")
    (OUTPUT_DIR / "grounding_report.md").write_text("\n".join(grounding_lines), encoding="utf-8")

    print(f"\nTerminé. Fichiers dans {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
