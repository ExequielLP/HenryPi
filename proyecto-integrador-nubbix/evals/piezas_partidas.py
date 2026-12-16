"""
PIEZAS PARTIDAS: cuenta, sin embeber nada, qué evidencias del golden no quedaron enteras en ningún chunk.

Una pieza partida no la puede recuperar ninguna búsqueda: ningún chunk la tiene completa.
Adaptado del notebook C2 del profe (Ejercicio 1).

Uso: python evals/piezas_partidas.py
"""

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ingest"))
from chunking import crear_chunks  # noqa: E402

GOLDEN = RAIZ / "evals" / "dataset.jsonl"


def normalizar_texto(texto):
    """Sin marcas de Markdown, espacios colapsados y en minúsculas."""
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", texto)).strip().lower()


def cubre(texto_chunk, alternativas):
    """¿El chunk contiene COMPLETA alguna de las alternativas de una pieza?"""
    return any(normalizar_texto(a) in normalizar_texto(texto_chunk) for a in alternativas)


def piezas_partidas(chunks, golden):
    """Piezas que ningún chunk contiene enteras: [(id de pregunta, pieza)]."""
    return [(g["id"], p) for g in golden for p in g["evidencia"]
            if not any(cubre(c.content, p) for c in chunks)]


if __name__ == "__main__":
    golden = [json.loads(l) for l in GOLDEN.read_text(encoding="utf-8").splitlines() if l.strip()]
    for estrategia in ("seccion", "fijo-120-35"):
        chunks = crear_chunks(estrategia)
        partidas = piezas_partidas(chunks, golden)
        print(f"{estrategia}: {len(chunks)} chunks · {len(partidas)} piezas partidas")
        for id_pregunta, pieza in partidas:
            print(f"   {id_pregunta}  {pieza[0][:70]}...")
