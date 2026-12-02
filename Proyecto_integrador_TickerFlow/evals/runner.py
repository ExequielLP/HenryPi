"""
RUNNER DE EVALS: el examen de la app.

Le pasa cada ticket de evals/dataset.jsonl a la IA de soporte y compara la categoría
que devuelve con la que escribimos nosotros (exact match).
Muestra el score global y el score por categoría.

Uso: python evals/runner.py [--version v1|v2]   (por defecto: v2, la que usa la app)
"""

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

# La carpeta del proyecto: subimos de evals/ a la raíz.
RAIZ = Path(__file__).resolve().parent.parent

# runner.py está en evals/, no en src/: le decimos a Python dónde buscar el código de la app (llm/...).
sys.path.insert(0, str(RAIZ / "src"))

# Las claves de los proveedores, antes de crearlos (igual que en main.py).
load_dotenv(RAIZ / ".env")

from llm import NubbixError, Router  # noqa: E402
from llm.contrato import responder_ticket  # noqa: E402

DATASET = RAIZ / "evals" / "dataset.jsonl"


def cargar_dataset() -> list[dict]:
    """Lee el dataset: cada línea es un caso, que se convierte en un diccionario."""
    with DATASET.open(encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]  # saltea las líneas vacías


def main() -> None:
    parser = argparse.ArgumentParser(description="Corre el examen con una versión del prompt de soporte.")
    parser.add_argument("--version", default="v2", help="versión del prompt de soporte (por defecto: v2)")
    version = parser.parse_args().version

    # Si la versión no existe, avisamos y terminamos, en vez de fallar con un error largo.
    if not (RAIZ / "prompts" / f"soporte_{version}.yaml").exists():
        print(f"No existe prompts/soporte_{version}.yaml", file=sys.stderr)
        sys.exit(2)

    print(f"Prompt de soporte: {version}")
    casos = cargar_dataset()
    print(f"Casos en el dataset: {len(casos)}\n")

    router = Router()  # Groq principal y Gemini plan B, igual que la app

    # Por categoría: [aciertos, total]. Ej: {"billing": [8, 8], "other": [5, 7]}
    conteo = {}

    resultados = []  # una fila por caso, para guardarla al final

    for caso in casos:
        try:
            # La IA de soporte responde el ticket; nos quedamos con la categoría.
            obtenida = responder_ticket(router, caso["ticket"], version=version).category
        except NubbixError as e:
            # Si la IA falla con este caso, cuenta como error y seguimos con el siguiente.
            print(f"[{caso['id']}] {e}", file=sys.stderr)
            obtenida = None

        # Exact match: ¿la categoría de la IA es la misma que escribimos nosotros?
        acierto = obtenida == caso["categoria_esperada"]
        marca = "✔" if acierto else "✘"
        print(f"{caso['id']}  {caso['categoria_esperada']:<10} → {str(obtenida):<10} {marca}")

        resultados.append({
            "id": caso["id"],
            "ticket": caso["ticket"],
            "categoria_esperada": caso["categoria_esperada"],
            "categoria_obtenida": str(obtenida) if obtenida else None,
            "acierto": acierto,
        })

        esperada = caso["categoria_esperada"]
        conteo.setdefault(esperada, [0, 0])  # si la categoría no está, arranca en [0, 0]
        conteo[esperada][0] += acierto  # True suma 1, False suma 0
        conteo[esperada][1] += 1

    UMBRAL = 0.70  # nota mínima por categoría (L5); se fija ANTES de ver los resultados

    print(f"\n{'categoría':<10} {'aciertos':>8} {'nota':>6}")
    for categoria, (aciertos, total) in conteo.items():
        nota = aciertos / total
        aviso = " ⚠ bajo el umbral" if nota < UMBRAL else ""
        print(f"{categoria:<10} {aciertos:>5}/{total:<2} {nota:>6.0%}{aviso}")

    total_aciertos = sum(a for a, _ in conteo.values())
    print(f"{'TOTAL':<10} {total_aciertos:>5}/{len(casos):<2} {total_aciertos / len(casos):>6.0%}")

    archivo = RAIZ / "evals" / f"resultados_{version}.jsonl"
    with archivo.open("w", encoding="utf-8") as f:
        for fila in resultados:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"\nResultados guardados en {archivo.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
