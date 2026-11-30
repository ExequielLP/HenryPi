"""
ROUTER: decide qué proveedor usar y tiene un plan B (fallback).

Solo se ocupa de CONSEGUIR una respuesta de algún proveedor.
Qué se le pide y si la respuesta es válida lo decide servicio.py.
"""

from openai import RateLimitError

from llm.gemini_provider import GeminiProvider
from llm.groq_provider import GroqProvider
from llm.retry import call_with_backoff


class Router:
    def __init__(self, primary: str = "groq", fallback: str = "gemini"):
        # Diccionario: nombre del proveedor -> objeto adaptador.
        self.adapters = {
            "groq": GroqProvider(),
            "gemini": GeminiProvider(),
        }
        self.primary = primary
        self.fallback = fallback

    def completar(self, system: str, user: str) -> tuple[str, str]:
        """Devuelve (texto de la respuesta, nombre del proveedor que respondió)."""
        try:
            # Plan A: el proveedor principal, con reintentos.
            texto = call_with_backoff(lambda: self.adapters[self.primary].completar(system, user))
            return texto, self.primary
        except RateLimitError:
            # Plan B: si tras todos los reintentos sigue sin cuota (error 429), usamos el respaldo.
            print(f"[router] {self.primary} sin cuota tras reintentar, usando {self.fallback}...")
            texto = call_with_backoff(lambda: self.adapters[self.fallback].completar(system, user))
            return texto, self.fallback
