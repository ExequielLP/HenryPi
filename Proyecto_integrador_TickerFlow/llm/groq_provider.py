"""
ADAPTADOR para Groq: sabe cómo hablar con la API de Groq,
pero por fuera cumple el mismo contrato que cualquier Provider.
"""

import os

from openai import OpenAI

from llm.base import Provider


class GroqProvider(Provider):
    def __init__(self):
        # __init__ se ejecuta al crear el objeto: GroqProvider()
        # Aquí preparamos el cliente y elegimos el modelo.
        self.client = OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=os.environ["GROQ_API_KEY"],
            max_retries=0,  # los reintentos los maneja nuestro llm/retry.py
        )
        self.model = "openai/gpt-oss-120b"

    def completar(self, system: str, user: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            # Sin stream=True: necesitamos la respuesta COMPLETA para validarla.
        )
        # Devolvemos el texto tal cual: limpiarlo y validarlo es trabajo de servicio.py.
        return response.choices[0].message.content
