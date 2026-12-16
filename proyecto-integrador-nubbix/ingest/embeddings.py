"""Embeddings del corpus de Nubbix (C1, Ejercicio 1)."""

import os
import statistics
import time

import numpy as np
from dotenv import load_dotenv
from google import genai

from chunking import TOKENIZADOR, crear_chunks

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


if __name__ == "__main__":
    # 1a · Los tokens de cada chunk, antes de embeber
    for estrategia in ("seccion", "fijo-120-35"):
        textos = [c.content for c in crear_chunks(estrategia)]
        tokens = [contar_tokens([t]) for t in textos]
        print(f"{estrategia}: {len(textos)} chunks · mín {min(tokens)} · "
              f"mediana {statistics.median(tokens):.0f} · máx {max(tokens)} · total {sum(tokens)}")

    # 1b · Embeber los chunks por API
    textos = [c.content for c in crear_chunks("seccion")]
    V, tokens, segundos = embeddear_api(textos)
    print(f"\nMatriz: {V.shape[0]} filas x {V.shape[1]} dimensiones · {tokens} tokens · {segundos:.2f} s")
