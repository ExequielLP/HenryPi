"""
PROMPTS VERSIONADOS.

- Lo que SE VERSIONA: el texto de cada prompt (prompts/<modelo>_vX.yaml).
  Regla: nunca se edita una versión que ya existe; un cambio es un archivo nuevo.
- Lo que NO se versiona: las variables de contexto (empresa, categorías) y el ticket.
  Se insertan en cada llamada.
"""

from pathlib import Path

import yaml

# Las variables de contexto se LEEN de la fuente única de verdad, no se escriben aquí.
from llm.dominio import CATEGORIAS, EMPRESA

# La carpeta prompts/ está en la raíz del proyecto: subimos de llm/ a src/ y de src/ a la raíz.
PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


def mensaje_usuario(ticket: str) -> str:
    """Los delimitadores separan el texto del cliente de nuestras instrucciones."""
    return f"<ticket>{ticket}</ticket>"


def renderizar_evaluador(version: str = "v1") -> str:
    """Lee el prompt del evaluador (YAML) y completa {empresa}."""
    ruta = PROMPTS_DIR / f"evaluador_{version}.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return datos["system"].format(empresa=EMPRESA)


def renderizar_soporte(version: str = "v1") -> str:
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
