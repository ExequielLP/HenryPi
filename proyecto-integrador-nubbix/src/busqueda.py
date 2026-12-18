"""Búsqueda sobre el índice en Chroma (C3): vectorial (y después BM25 e híbrida)."""

import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from itertools import zip_longest
from pathlib import Path

import chromadb
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ingest"))
from embeddings import MODELO_API, embeddear_api  # noqa: E402

cliente = chromadb.PersistentClient(path=str(RAIZ / "data" / "chroma"))


def buscar_vectorial(pregunta, estrategia, k=5, vector=None, where=None):
    """Ids de los k chunks más parecidos, según Chroma. `where`: filtro por metadatos."""
    coleccion = cliente.get_collection(estrategia)
    assert coleccion.metadata["modelo"] == MODELO_API, "la colección se hizo con otro modelo"
    if vector is None:
        vector = embeddear_api([pregunta])[0][0]
    return coleccion.query(query_embeddings=[vector], n_results=k, where=where, include=[])["ids"][0]


# BM25 (C3, celda 8): búsqueda por palabras
STOP = set("""a al algo como con cual cuales cuando cuanto cuanta cuantos de del desde donde el ella ellos en entre
era es esa ese eso esta estas este esto estos fue ha hay la las le les lo los me mi mis muy mas nos o para pero por
porque que se si sin sobre su sus te tengo tiene tu un una uno unos unas y ya yo e u puedo puede hace tan""".split())


def tokenizar(texto):
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return [w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP]


class BM25:
    def __init__(self, textos, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenizar(t)) for t in textos]
        self.largos = np.array([sum(d.values()) for d in self.docs])
        self.promedio = self.largos.mean()
        self.df = Counter(t for d in self.docs for t in d)
        self.N = len(self.docs)

    def idf(self, t):
        return math.log(1 + (self.N - self.df[t] + 0.5) / (self.df[t] + 0.5))

    def puntajes(self, pregunta):
        s = np.zeros(self.N)
        for t in set(tokenizar(pregunta)):
            for i, d in enumerate(self.docs):
                if d[t]:
                    s[i] += self.idf(t)
        return s


_bm25 = {}  # un BM25 por estrategia; se arma la primera vez que se usa


def buscar_bm25(pregunta, estrategia, k=5):
    """Ids de los k chunks con más palabras en común con la pregunta (los textos salen de Chroma)."""
    if estrategia not in _bm25:
        datos = cliente.get_collection(estrategia).get(include=["documents"])
        _bm25[estrategia] = (BM25(datos["documents"]), datos["ids"])
    bm25, ids = _bm25[estrategia]
    s = bm25.puntajes(pregunta)
    return [ids[i] for i in np.argsort(-s)[:k] if s[i] > 0]


# Híbrida (C3, celda 10): fusión de rankings con RRF
def fusion_rrf(rankings, k=60):
    puntajes = defaultdict(float)
    for ranking in rankings:
        for posicion, id_ in enumerate(ranking, 1):
            puntajes[id_] += 1 / (k + posicion)
    return sorted(puntajes.items(), key=lambda x: -x[1])


def buscar_hibrida(pregunta, estrategia, k=5, vector=None):
    """Top-20 vectorial + top-20 BM25, fusionados con RRF; devuelve los k primeros ids."""
    rankings = [buscar_vectorial(pregunta, estrategia, 20, vector), buscar_bm25(pregunta, estrategia, 20)]
    return [id_ for id_, _ in fusion_rrf(rankings)[:k]]


if __name__ == "__main__":
    # Prueba (C3, celda 5): el top-5 de Chroma tiene que ser igual al de la cuenta exacta con numpy
    pregunta = "¿Quién me tiene que autorizar si necesito entrar a producción?"
    v = embeddear_api([pregunta])[0][0]

    for estrategia in ("seccion", "fijo-120-35"):
        indice = np.load(RAIZ / "data" / "chroma" / f"{estrategia}.npz")
        ids = indice["ids"].tolist()
        M = indice["vectores"]
        exacto = [ids[i] for i in np.argsort(-(M @ v / np.linalg.norm(M, axis=1) / np.linalg.norm(v)))[:5]]
        chroma = buscar_vectorial(pregunta, estrategia, 5, v)

        print(f"\n{estrategia}")
        print(f"{'numpy (exacto)':<45}{'Chroma':<45}")
        for a, b in zip(exacto, chroma):
            print(f"{a:<45}{b:<45}")
        print(f"¿El mismo top-5? {exacto == chroma}")

    # Los 3 buscadores con la misma pregunta (a ojo; las métricas van en evals/runner.py)
    print(f"\nPregunta: {pregunta}")
    for estrategia in ("seccion", "fijo-120-35"):
        filas = zip_longest(buscar_vectorial(pregunta, estrategia, 5, v),
                            buscar_bm25(pregunta, estrategia, 5),
                            buscar_hibrida(pregunta, estrategia, 5, v), fillvalue="—")
        print(f"\n{estrategia}")
        print(f"{'#':<3}{'vectorial':<50}{'bm25':<50}{'hibrida':<50}")
        for i, (a, b, c) in enumerate(filas, 1):
            print(f"{i:<3}{a:<50}{b:<50}{c:<50}")
