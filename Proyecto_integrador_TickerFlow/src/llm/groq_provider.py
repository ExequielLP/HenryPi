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
            timeout=60,  # segundos de espera; sin esto, la CLI podría quedar colgada 10 minutos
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
        # Devolvemos el texto tal cual: limpiarlo y validarlo es trabajo de quien lo llama (por ejemplo, contrato.py).
        # Si vino sin texto (None), devolvemos "": Pydantic lo rechaza y se vuelve a pedir.
        return response.choices[0].message.content or ""
