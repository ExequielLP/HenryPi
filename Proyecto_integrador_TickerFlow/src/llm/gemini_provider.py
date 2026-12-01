"""
ADAPTADOR para Gemini (Google): usa la API compatible con OpenAI de Google.
Por fuera se ve igual que GroqProvider: completar(system, user) -> str.
"""

import os

from openai import OpenAI

from llm.base import Provider


class GeminiProvider(Provider):
    def __init__(self):
        self.client = OpenAI(
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            api_key=os.environ["GEMINI_API_KEY"],
            max_retries=0,  # los reintentos los maneja nuestro llm/retry.py
            timeout=60,  # segundos de espera; sin esto, la CLI podría quedar colgada 10 minutos
        )
        # Si da error 404, revisa el nombre exacto del modelo en Google AI Studio.
        self.model = "gemini-3.7-flash"

    def completar(self, system: str, user: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        # Si vino sin texto (None), devolvemos "": Pydantic lo rechaza y se vuelve a pedir.
        return response.choices[0].message.content or ""
