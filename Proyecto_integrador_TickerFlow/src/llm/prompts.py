"""
PROMPTS VERSIONADOS.

- Lo que SE VERSIONA: el texto de cada plantilla (prompts/resumen_vX.txt).
  Regla: nunca se edita una versión que ya existe; un cambio es un archivo nuevo.
- Lo que NO se versiona: las variables de contexto (empresa, prioridades) y el ticket.
  Se insertan en cada llamada.
"""

from pathlib import Path

import yaml

# Las variables de contexto se LEEN de la fuente única de verdad, no se escriben aquí.
from llm.dominio import CATEGORIAS, EMPRESA, PRIORIDADES

# La carpeta prompts/ está en la raíz del proyecto: subimos de llm/ a src/ y de src/ a la raíz.
PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"

VARIABLES_FIJAS = {"empresa": EMPRESA}


def versiones() -> list[str]:
    """Todas las versiones disponibles, por ejemplo ['v1', 'v2']."""
    return sorted(p.stem.removeprefix("resumen_") for p in PROMPTS_DIR.glob("resumen_*.txt"))


def cargar_plantilla(version: str) -> str:
    """Lee el texto de la plantilla tal como está en el archivo."""
    ruta = PROMPTS_DIR / f"resumen_{version}.txt"
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta.name}. Versiones disponibles: {versiones()}")
    return ruta.read_text(encoding="utf-8")


def renderizar_system(version: str) -> str:
    """
    "Renderizar" = completar la plantilla con los valores reales.
    .format() reemplaza cada {variable} por su valor; las llaves dobles {{ }}
    quedan como llaves simples (así escribimos el JSON literal en la plantilla).
    """
    prioridades = "\n".join(f"- {nombre}: {desc}" for nombre, desc in PRIORIDADES.items())
    valores = {**VARIABLES_FIJAS, "prioridades": prioridades}
    return cargar_plantilla(version).format(**valores)


def mensaje_usuario(ticket: str) -> str:
    """Los delimitadores separan el texto del cliente de nuestras instrucciones."""
    return f"<ticket>{ticket}</ticket>"


def renderizar_evaluador(version: str = "v1") -> str:
    """Lee el prompt del evaluador (YAML) y completa {empresa}."""
    ruta = PROMPTS_DIR / f"evaluador_{version}.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return datos["system"].format(empresa=EMPRESA)


def renderizar_soporte(version: str = "v2") -> str:
    """Lee el prompt de soporte (YAML) y completa {empresa} y {categorias}."""
    ruta = PROMPTS_DIR / f"soporte_{version}.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    categorias = "\n".join(f"- {nombre}: {desc}" for nombre, desc in CATEGORIAS.items())
    return datos["system"].format(empresa=EMPRESA, categorias=categorias)


def renderizar_revisor(version: str = "v1") -> str:
    """Lee el prompt del revisor (YAML) y completa {empresa} y {categorias}."""
    ruta = PROMPTS_DIR / f"revisor_{version}.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    categorias = "\n".join(f"- {nombre}: {desc}" for nombre, desc in CATEGORIAS.items())
    return datos["system"].format(empresa=EMPRESA, categorias=categorias)
