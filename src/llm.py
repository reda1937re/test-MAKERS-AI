"""
Client fin autour de l'API Gemini (Google AI Studio, offre gratuite).

Choix : appel API nu (pas de LangChain/LlamaIndex). Le pipeline ne fait
qu'un seul type d'appel (texte in, texte out, sans function-calling ni
étapes d'agent), donc un framework n'apporterait aucune valeur ici.

Pourquoi Gemini plutôt qu'un autre fournisseur : le brief autorise
explicitement "la clé/le compte de votre choix, par ex. une offre
gratuite". L'API Google AI Studio (https://aistudio.google.com/apikey) ne
demande pas de carte bancaire pour son offre gratuite, contrairement à
l'API Anthropic — c'est le seul critère qui a motivé ce choix, pas une
préférence de qualité de modèle.
"""
import os
from google import genai
from google.genai import types

DEFAULT_MODEL = os.environ.get("VERDALIA_MODEL", "gemini-flash-latest")
MAX_TOKENS = int(os.environ.get("VERDALIA_MAX_TOKENS", "3000"))

_client = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GOOGLE_API_KEY n'est pas défini. Créez une clé gratuite sur "
                "https://aistudio.google.com/apikey puis : "
                "export GOOGLE_API_KEY=AIza..."
            )
        _client = genai.Client(api_key=api_key)
    return _client


def complete(system: str, user: str, model: str = None, max_tokens: int = None) -> str:
    client = get_client()
    resp = client.models.generate_content(
        model=model or DEFAULT_MODEL,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=max_tokens or MAX_TOKENS,
        ),
    )
    return resp.text
