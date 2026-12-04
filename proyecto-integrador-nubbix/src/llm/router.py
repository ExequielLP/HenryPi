"""
ROUTER: decide qué proveedor usar y tiene un plan B (fallback).

Solo se ocupa de CONSEGUIR una respuesta de algún proveedor, y de registrar sus métricas.
Qué se le pide y si la respuesta es válida lo decide quien lo llama (por ejemplo, contrato.py).
"""

import sys
import time

from openai import APIConnectionError, InternalServerError, RateLimitError

from llm.base import RespuestaLLM
from llm.contrato import ErrorSistema
from llm.gemini_provider import GeminiProvider
from llm.groq_provider import GroqProvider
from llm.metricas import registrar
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

    def _llamar(self, nombre: str, system: str, user: str, etapa: str) -> RespuestaLLM:
        """UNA llamada a un proveedor: mide cuánto tarda y guarda la línea de métricas."""
        proveedor = self.adapters[nombre]
        inicio = time.perf_counter()  # la latencia se mide SOLO alrededor de la llamada
        respuesta = proveedor.completar(system, user)
        latencia = time.perf_counter() - inicio
        # Solo llegamos acá si la llamada funcionó: las que fallan no traen tokens.
        registrar(etapa, nombre, proveedor.model, respuesta, latencia)
        return respuesta

    def completar(self, system: str, user: str, etapa: str = "") -> tuple[str, str]:
        """Devuelve (texto de la respuesta, nombre del proveedor que respondió).
        `etapa` indica qué parte del flujo llama (evaluador, soporte o revisor) y se guarda en las métricas."""
        try:
            # Plan A: el proveedor principal, con reintentos.
            respuesta = call_with_backoff(lambda: self._llamar(self.primary, system, user, etapa))
            return respuesta.texto, self.primary
        except ERRORES_TEMPORALES as e:
            # Plan B: usamos el respaldo. Si es falta de cuota (429), antes ya se reintentó.
            print(f"[router] {self.primary} falló ({e.__class__.__name__}), usando {self.fallback}...", file=sys.stderr)
            respuesta = call_with_backoff(lambda: self._llamar(self.fallback, system, user, etapa))
            return respuesta.texto, self.fallback
