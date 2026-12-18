"""Ingesta: corpus → chunks → embeddings → .npz (respaldo) → Chroma.
Uso: python ingest/ingest.py --estrategia seccion   (o fijo-120-35)
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import chromadb
import numpy as np

from chunking import crear_chunks
from embeddings import MODELO_API, embeddear_api

CARPETA = Path(__file__).resolve().parent.parent / "data" / "chroma"


def indexar(estrategia):
    # 1 · Chunking
    chunks = crear_chunks(estrategia)
    ids = [c.chunk_id for c in chunks]
    textos = [c.content for c in chunks]
    metadatos = [{k: v for k, v in asdict(c).items() if k not in ("chunk_id", "content")} for c in chunks]

    # 2 · Embeber (la única llamada a Gemini)
    vectores, tokens, segundos = embeddear_api(textos)

    # 3 · Respaldo .npz: sirve para migrar a otra base sin volver a embeber
    CARPETA.mkdir(parents=True, exist_ok=True)
    np.savez(CARPETA / f"{estrategia}.npz", vectores=vectores, ids=np.array(ids), textos=np.array(textos),
             metadatos=np.array([json.dumps(m, ensure_ascii=False) for m in metadatos]), modelo=MODELO_API)

    # 4 · Chroma: una colección por estrategia 
    cliente = chromadb.PersistentClient(path=str(CARPETA))
    if estrategia in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(estrategia)
    coleccion = cliente.create_collection(
        estrategia,
        configuration={"hnsw": {"space": "cosine"}},          # por defecto:
        embedding_function=None,                              # los vectores los ponemos nosotros
        metadata={"modelo": MODELO_API, "dimension": int(vectores.shape[1])},
    )
    coleccion.upsert(ids=ids, embeddings=vectores, documents=textos, metadatas=metadatos)

    print(f"{coleccion.name}: {coleccion.count()} registros · {vectores.shape[1]} dimensiones · "
          f"{tokens} tokens · {segundos:.2f} s · {coleccion.metadata}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--estrategia", required=True, help='"seccion" o "fijo-<tamaño>-<overlap>"')
    indexar(parser.parse_args().estrategia)
