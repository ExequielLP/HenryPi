"""
ROUTER: decide qué proveedor usar y tiene un plan B (fallback).

Solo se ocupa de CONSEGUIR una respuesta de algún proveedor.
Qué se le pide y si la respuesta es válida lo decide quien lo llama (por ejemplo, contrato.py).
"""

import sys

from openai import APIConnectionError, InternalServerError, RateLimitError

from llm.contrato import ErrorSistema
from llm.gemini_provider import GeminiProvider
from llm.groq_provider import GroqProvider
from llm.retry import call_with_backoff

# Errores temporales: con cualquiera de estos, probamos con el otro proveedor.
# Una clave inválida (401) NO está: hay que corregirla, no taparla con el plan B.
ERRORES_TEMPORALES = (
    RateLimitError,  # sin cuota (429)
    InternalServerError,  # proveedor saturado o con una falla interna (5xx)
    APIConnectionError,  # falla la conexión o se agota la espera
)


class Router:
    def __init__(self, primary: str = "groq", fallback: str = "gemini"):
        # Diccionario: nombre del proveedor -> objeto adaptador.
        try:
            self.adapters = {
                "groq": GroqProvider(),
                "gemini": GeminiProvider(),
            }
        except KeyError as e:
            # Falta una clave en el .env: avisamos cuál es (el nombre, nunca el valor).
            raise ErrorSistema(f"Falta la variable de entorno {e.args[0]}") from e
        self.primary = primary
        self.fallback = fallback

    def completar(self, system: str, user: str) -> tuple[str, str]:
        """Devuelve (texto de la respuesta, nombre del proveedor que respondió)."""
        try:
            # Plan A: el proveedor principal, con reintentos.
            texto = call_with_backoff(lambda: self.adapters[self.primary].completar(system, user))
            return texto, self.primary
        except ERRORES_TEMPORALES as e:
            # Plan B: usamos el respaldo. Si es falta de cuota (429), antes ya se reintentó.
            print(f"[router] {self.primary} falló ({e.__class__.__name__}), usando {self.fallback}...", file=sys.stderr)
            texto = call_with_backoff(lambda: self.adapters[self.fallback].completar(system, user))
            return texto, self.fallback
