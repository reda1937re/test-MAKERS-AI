from .prompts import SYSTEM_PROMPT, build_context
from .llm import complete

QA_SUFFIX = """\

Réponds à la question ci-dessous. 3 à 8 phrases suffisent en général — \
sois direct, cite les chiffres/dates pertinents, et si la réponse implique \
une action, dis-le clairement.

Question : {question}
"""


def answer_question(question: str, metrics: dict, notes: dict) -> str:
    context = build_context(metrics, notes)
    user_msg = f"{context}\n\n---\n\n{QA_SUFFIX.format(question=question)}"
    return complete(system=SYSTEM_PROMPT, user=user_msg, max_tokens=1200)


DEFAULT_QUESTIONS = [
    "Quel site a eu la pire qualité ce mois-ci, et que s'y passe-t-il ?",
    "Quels sites dépassent actuellement le seuil d'escalade qualité, et depuis quand ?",
    "Nos retards d'expédition sont-ils ponctuels ou récurrents ?",
    "La canicule d'avril a-t-elle vraiment affecté le rendement ?",
    "Que doivent corriger les opérations en priorité ?",
]
