"""
COMPARAR: pone lado a lado los resultados guardados de cada versión del prompt.

Lee evals/m1/resultados_*.jsonl (los guarda runner.py). NO llama a la IA: es gratis e instantáneo.

Uso: python evals/m1/comparar.py
"""

import json
from pathlib import Path

CARPETA = Path(__file__).resolve().parent  # la carpeta evals/m1/
CATEGORIAS = ["billing", "technical", "account", "other"]
UMBRAL = 0.70  # el mismo mínimo por categoría que usa runner.py
DATASET = CARPETA / "dataset.jsonl"
DIFICULTADES = ["facil", "ambiguo", "dificil"]


def leer(archivo: Path) -> list[dict]:
    """Lee un archivo de resultados: una fila (diccionario) por caso."""
    with archivo.open(encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def main() -> None:
    # 1. Buscar todas las versiones guardadas: {"v1": [filas...], "v2": [filas...]}
    versiones = {
        archivo.stem.removeprefix("resultados_"): leer(archivo)
        for archivo in sorted(CARPETA.glob("resultados_*.jsonl"))
    }
    if len(versiones) < 2:
        print("Hacen falta al menos 2 versiones. Corré: python evals/m1/runner.py --version v1")
        return

    # 2. Tabla: score por categoría, total y costo de cada versión
    print(f"{'versión':<8}" + "".join(f"{c:>11}" for c in CATEGORIAS)
          + f"{'TOTAL':>8}{'COSTO':>11}{'COSTO/ACIERTO':>15}")
    resumen = {}  # lo que hace falta para la conclusión: {"v1": {"total": 0.77, ...}}
    for version, filas in versiones.items():
        celdas = ""
        bajo_umbral = []
        for categoria in CATEGORIAS:
            de_esta = [f for f in filas if f["categoria_esperada"] == categoria]
            nota = sum(f["acierto"] for f in de_esta) / len(de_esta)
            aviso = " ⚠" if nota < UMBRAL else "  "
            if nota < UMBRAL:
                bajo_umbral.append(categoria)
            celdas += f"{nota:>9.0%}{aviso}"
        total = sum(f["acierto"] for f in filas) / len(filas)

        # Costo por acierto = costo total ÷ aciertos (L5, paso 5.6): une calidad y precio en un número.
        aciertos = sum(f["acierto"] for f in filas)
        if all("costo_usd" in f for f in filas):
            costo = sum(f["costo_usd"] for f in filas)
            por_acierto = costo / aciertos if aciertos else float("inf")
            columnas_costo = f"{'$' + format(costo, '.4f'):>11}{'$' + format(por_acierto, '.6f'):>15}"
        else:
            # Resultados guardados antes de que runner.py registrara el costo.
            por_acierto = None
            columnas_costo = f"{'—':>11}{'—':>15}"

        resumen[version] = {"total": total, "por_acierto": por_acierto, "bajo_umbral": bajo_umbral}
        print(f"{version:<8}{celdas}{total:>8.0%}{columnas_costo}")

    # 3. Conclusión: datos para decidir. La decisión final y su justificación son nuestras.
    candidatas = [v for v, r in resumen.items() if not r["bajo_umbral"]]
    print(f"\nPasan el umbral de {UMBRAL:.0%} en todas las categorías: {', '.join(candidatas) or 'ninguna'}")
    if candidatas:
        mejor = max(candidatas, key=lambda v: resumen[v]["total"])
        con_costo = [v for v in candidatas if resumen[v]["por_acierto"] is not None]
        if con_costo:
            barata = min(con_costo, key=lambda v: resumen[v]["por_acierto"])
            print(f"Mejor score: {mejor} · Más barata por acierto: {barata}")
        else:
            print(f"Mejor score: {mejor} · Sin datos de costo: volvé a correr runner.py con cada versión")

    # Score por dificultad. La dificultad sale del dataset (sirve también para resultados viejos).
    dificultad = {c["id"]: c["dificultad"] for c in leer(DATASET)}

    print(f"\n{'versión':<8}" + "".join(f"{d:>11}" for d in DIFICULTADES))
    for version, filas in versiones.items():
        celdas = ""
        for d in DIFICULTADES:
            de_esta = [f for f in filas if dificultad.get(f["id"]) == d]
            celdas += f"{sum(f['acierto'] for f in de_esta) / len(de_esta):>11.0%}" if de_esta else f"{'—':>11}"
        print(f"{version:<8}{celdas}")

    # 4. Juntar los resultados por caso: {"T-011": {"v1": fila, "v2": fila}}
    por_id = {}
    for version, filas in versiones.items():
        for fila in filas:
            por_id.setdefault(fila["id"], {})[version] = fila

    # 5. Mostrar los casos donde una versión acertó y otra no
    print("\nCasos con resultado distinto entre versiones:")
    hubo = False
    for caso_id, por_version in por_id.items():
        aciertos = {f["acierto"] for f in por_version.values()}
        if len(aciertos) > 1:  # hay True y False: el resultado cambió
            hubo = True
            esperada = next(iter(por_version.values()))["categoria_esperada"]
            detalle = "   ".join(
                f"{v}: {f['categoria_obtenida']} {'✔' if f['acierto'] else '✘'}"
                for v, f in por_version.items()
            )
            print(f"  {caso_id}  {esperada:<10} ({dificultad.get(caso_id, '?')})  {detalle}")
    if not hubo:
        print("  ninguno: todas las versiones acertaron y fallaron en los mismos casos")


if __name__ == "__main__":
    main()
