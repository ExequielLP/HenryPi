"""Embeddings con Gemini: herramientas que usan la ingesta (ingest.py) y la búsqueda (src/)."""

import os
import time

import numpy as np
from dotenv import load_dotenv
from google import genai

from chunking import TOKENIZADOR

load_dotenv()
cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODELO_API = "gemini-embedding-001"
TAMANIO_LOTE = 100   # máximo de textos por pedido a Gemini


def contar_tokens(textos):
    """Total de tokens de una lista de textos """
    return sum(len(TOKENIZADOR.encode(t)) for t in textos)


def _pedir_lote(lote):
    """Un pedido a Gemini. Si pide esperar (límite por minuto), espera 30 s y reintenta."""
    for intento in range(8):
        try:
            r = cliente.models.embed_content(model=MODELO_API, contents=lote)
            return [e.values for e in r.embeddings]
        except Exception as e:
            error = str(e)
            if ("429" in error or "RESOURCE_EXHAUSTED" in error or "503" in error) and intento < 7:
                print("   (Gemini con límite por minuto: espero 30 s y reintento)")
                time.sleep(30)
            else:
                raise


def embeddear_api(textos):
    """Devuelve (matriz n x dim, tokens estimados, segundos). Una fila por texto, en el orden original."""
    t0 = time.perf_counter()
    vectores = []
    for i in range(0, len(textos), TAMANIO_LOTE):
        lote = textos[i:i + TAMANIO_LOTE]
        respuesta = _pedir_lote(lote)
        assert len(respuesta) == len(lote), "la API devolvió una cantidad distinta de vectores"
        vectores.extend(respuesta)
    return np.array(vectores, dtype=np.float32), contar_tokens(textos), time.perf_counter() - t0
