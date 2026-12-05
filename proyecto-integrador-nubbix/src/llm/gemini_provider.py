"""
ADAPTADOR para Gemini (Google): usa la API compatible con OpenAI de Google.
Por fuera se ve igual que GroqProvider: completar(system, user) -> RespuestaLLM.
"""

import os

from openai import OpenAI

from llm.base import MAX_TOKENS, TEMPERATURA, Provider, RespuestaLLM, desde_openai


class GeminiProvider(Provider):
    def __init__(self):
        self.client = OpenAI(
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            api_key=os.environ["GEMINI_API_KEY"],
            max_retries=0,  # los reintentos los maneja nuestro llm/retry.py
            timeout=120,  # segundos de espera: Gemini puede tardar ~50 s en responder; sin tope, la CLI podría quedar colgada 10 minutos
        )
        # Si da error 404, revisa el nombre exacto del modelo en Google AI Studio.
        # gemini-3.7-flash ya no está en AI Studio: la API manda esos pedidos a gemini-3.8-flash.
        self.model = "gemini-3.8-flash"

    def completar(self, system: str, user: str) -> RespuestaLLM:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=TEMPERATURA,  # respuestas estables (ver base.py)
            max_tokens=MAX_TOKENS,  # tope de tokens de salida (ver base.py)
        )
        # Devolvemos el texto junto con los tokens que usó (igual que GroqProvider).
        return desde_openai(response)
