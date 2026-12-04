"""
ADAPTADOR para Groq: sabe cómo hablar con la API de Groq,
pero por fuera cumple el mismo contrato que cualquier Provider.
"""

import os

from openai import OpenAI

from llm.base import MAX_TOKENS, TEMPERATURA, Provider, RespuestaLLM, desde_openai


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

    def completar(self, system: str, user: str) -> RespuestaLLM:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=TEMPERATURA,  # respuestas estables (ver base.py)
            max_tokens=MAX_TOKENS,  # tope de tokens de salida (ver base.py)
            # Sin stream=True: necesitamos la respuesta COMPLETA para validarla.
        )
        # Devolvemos el texto tal cual, junto con los tokens que usó.
        # Limpiarlo y validarlo es trabajo de quien lo llama (por ejemplo, contrato.py).
        return desde_openai(response)
