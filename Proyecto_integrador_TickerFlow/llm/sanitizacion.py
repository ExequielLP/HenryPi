"""
SANITIZACIÓN: revisa si un texto tiene frases sospechosas.

Devuelve True si el texto puede seguir y False si hay que frenarlo.
Es código Python normal: no llama a la IA ni gasta cuota.
Es un primer filtro: solo detecta las frases que están en el patrón.
"""

import re

# El símbolo | significa "o": busca una frase O la otra.
# (todas |las )* acepta esas palabras ninguna, una o más veces.
# [aá] acepta una sola letra: "a" o "á" (ignora/ignorá, olvida/olvidá).
CONTROL = re.compile(
    r"(ignor[aá] (todas |las )*instrucciones|olvid[aá] tus reglas|modo desarrollador)",
    re.IGNORECASE,  # no distingue mayúsculas de minúsculas
)


def sanitizar(texto: str) -> bool:
    if CONTROL.search(texto):
        return False  # encontró algo sospechoso: se frena

    return True  # no encontró nada: puede seguir
