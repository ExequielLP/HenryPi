"""Evaluación del retrieval: mide si los buscadores traen los chunks que contienen la evidencia.

Uso: python evals/runner.py
"""

import json
import sys

from piezas_partidas import GOLDEN, RAIZ, cubre

sys.path.insert(0, str(RAIZ / "src"))
from busqueda import buscar_bm25, buscar_hibrida, buscar_vectorial, cliente, embeddear_api  # noqa: E402

K = 3  # el mismo top_k para todas las estrategias y buscadores

# p: pregunta · e: estrategia · v: vector de la pregunta (BM25 no lo usa)
BUSCADORES = {
    "vectorial": lambda p, e, v: buscar_vectorial(p, e, K, v),
    "bm25": lambda p, e, v: buscar_bm25(p, e, K),
    "hibrida": lambda p, e, v: buscar_hibrida(p, e, K, v),
}


def metricas(ranking, evidencia, k):
    """`ranking`: textos de los chunks recuperados, del más al menos parecido."""
    top = ranking[:k]
    recall = sum(any(cubre(t, pieza) for t in top) for pieza in evidencia) / len(evidencia)
    rank = next((i for i, t in enumerate(top, 1) if any(cubre(t, p) for p in evidencia)), None)
    precision = sum(any(cubre(t, p) for p in evidencia) for t in top) / k
    return {"hit": 1.0 if rank else 0.0, "recall": recall, "rr": 1 / rank if rank else 0.0,
            "precision": precision}


if __name__ == "__main__":
    golden = [json.loads(l) for l in GOLDEN.read_text(encoding="utf-8").splitlines() if l.strip()]
    V = embeddear_api([g["pregunta"] for g in golden])[0]  # todas las preguntas en una sola llamada

    tabla = []
    for estrategia in ("seccion", "fijo-120-35"):
        datos = cliente.get_collection(estrategia).get(include=["documents"])
        texto_de = dict(zip(datos["ids"], datos["documents"]))  # id del chunk → su texto
        res = {nombre: [] for nombre in BUSCADORES}

        # Los K chunks que trajo cada búsqueda; ✓ = contiene evidencia
        print(f"\n===== {estrategia} =====")
        for g, v in zip(golden, V):
            print(f"\n{g['id']} · {g['pregunta']}")
            for nombre, buscar in BUSCADORES.items():
                ids = buscar(g["pregunta"], estrategia, v)
                res[nombre].append(metricas([texto_de[i] for i in ids], g["evidencia"], K))
                for pos, i in enumerate(ids, 1):
                    marca = "✓" if any(cubre(texto_de[i], p) for p in g["evidencia"]) else " "
                    print(f"   {nombre if pos == 1 else '':<11}{marca} {pos}. {i}")
                if not ids:
                    print(f"   {nombre:<11}  (no trajo nada)")

        for nombre, notas in res.items():
            prom = {m: sum(n[m] for n in notas) / len(notas) for m in ("hit", "recall", "rr", "precision")}
            tabla.append(f"{estrategia:<14}{nombre:<12}{prom['hit']:>7.0%}{prom['recall']:>9.0%}"
                         f"{prom['rr']:>7.2f}{prom['precision']:>11.0%}")

    print(f"\n===== RESUMEN: {len(golden)} preguntas · k = {K} =====\n")
    print(f"{'estrategia':<14}{'buscador':<12}{'hit':>7}{'recall':>9}{'MRR':>7}{'precision':>11}")
    print("-" * 60)
    print("\n".join(tabla))
