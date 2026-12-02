"""
MÉTRICAS: cada llamada a la IA agrega UNA línea a data/metrics.jsonl.

Guarda la fecha, la etapa, el proveedor, los tokens, la latencia y el costo.
El archivo es "append-only": solo se agregan líneas, nunca se borra ni se pisa lo anterior.
El costo es reproducible: cualquiera puede rehacer la cuenta con los tokens guardados y la tabla PRECIOS.
"""

import json
from datetime import datetime
from pathlib import Path

from llm.base import RespuestaLLM

# data/ está en la raíz del proyecto: subimos de llm/ a src/ y de src/ a la raíz.
ARCHIVO = Path(__file__).resolve().parent.parent.parent / "data" / "metrics.jsonl"

# USD por 1 millón de tokens: (entrada, salida). La API no informa el costo: solo los tokens.
# Consultado el 2026-12-02 en las páginas oficiales:
# - Groq: console.groq.com/docs/model/openai/gpt-oss-120b
# - Google: aistudio.google.com/docs/pricing. gemini-3.7-flash ya responde con gemini-3.8-flash.
#   Es un precio de lanzamiento hasta el 31/12/2026; desde el 1/1/2027 pasa a (1.50, 7.50).
PRECIOS = {
    "openai/gpt-oss-120b": (0.33, 0.71),
    "gemini-3.7-flash": (0.75, 3.75),
}


def calcular_costo(modelo: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Costo en USD: tokens de entrada × su precio + tokens de salida × su precio."""
    precio_entrada, precio_salida = PRECIOS[modelo]
    return prompt_tokens / 1_000_000 * precio_entrada + completion_tokens / 1_000_000 * precio_salida


def registrar(etapa: str, proveedor: str, modelo: str, respuesta: RespuestaLLM, latencia_s: float) -> None:
    """Agrega una línea a data/metrics.jsonl con los datos de UNA llamada."""
    fila = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),  # fecha y hora local
        "etapa": etapa,  # qué parte del flujo hizo la llamada: evaluador, soporte o revisor
        "proveedor": proveedor,
        "modelo": modelo,
        "prompt_tokens": respuesta.prompt_tokens,
        "completion_tokens": respuesta.completion_tokens,
        "total_tokens": respuesta.total_tokens,
        "latencia_s": round(latencia_s, 3),
        "costo_usd": round(calcular_costo(modelo, respuesta.prompt_tokens, respuesta.completion_tokens), 8),
    }
    ARCHIVO.parent.mkdir(exist_ok=True)  # crea data/ si no existe
    # "a" = append: agrega al final. Con "w" se borraría todo lo anterior.
    with ARCHIVO.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")
