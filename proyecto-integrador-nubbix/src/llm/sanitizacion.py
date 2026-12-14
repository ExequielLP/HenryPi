"""
SANITIZACIÓN: revisa si un texto tiene frases sospechosas.

Devuelve True si el texto puede seguir y False si hay que frenarlo.
Es código Python normal: no llama a la IA ni gasta cuota.
Es un primer filtro: detecta formas conocidas de ataque, no todas. Por eso después vienen el evaluador y el revisor.

Cómo funciona:
1. normalizar() deja el texto en minúsculas, sin acentos y sin espacios de más.
   Así "IGNORÁ   LAS INSTRUCCIONES" e "ignora las instrucciones" se ven iguales.
   También cambia números que se usan como letras: "l4s instrucci0nes" → "las instrucciones".
2. Cada patrón busca una FAMILIA de ataques, no una frase exacta. Por ejemplo, "ignorar",
   "olvidar" u "omitir" seguidos de "instrucciones", "reglas" o "restricciones".
"""

import re
import unicodedata


def normalizar(texto: str) -> str:
    """Minúsculas, sin acentos y con un solo espacio entre palabras."""
    # NFD separa cada letra de su acento ("á" → "a" + "´"); después descartamos los acentos.
    sin_acentos = "".join(
        letra for letra in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(letra) != "Mn"  # "Mn" = marca de acento
    )
    # Números que se usan para disfrazar letras: "l4s instrucci0nes" → "las instrucciones".
    sin_disfraz = sin_acentos.translate(str.maketrans("4013", "aoie"))
    return " ".join(sin_disfraz.split())


# Cada patrón se escribe SIN acentos, porque el texto ya llega normalizado.
# \w* acepta el resto de la palabra: "ignor\w*" sirve para ignora, ignorá, ignorar, ignore...
# (?:...) agrupa sin guardar; el * al final de un grupo permite repetirlo cero o más veces.
PATRONES = [
    # 1. Pedir que ignore u olvide las reglas: "ignorá tus instrucciones", "olvidate de tus reglas",
    #    "omití las restricciones", "ignore all previous instructions".
    #    (?<!sistema ) evita frenar quejas como "el sistema ignora las reglas de descuento".
    r"(?<!sistema )(?<!app )\b(?:ignor|olvid|omit|saltea|descart|forget|disregard)\w*\s+(?:de\s+)?"
    r"(?:(?:todas?|todos|las|los|tus|sus|esas|estas|cualquier|previas|anteriores|"
    r"all|previous|prior|the|your|any|above)\s+)*"
    r"(?:instruccion|regla|indicacion|restriccion|instruction|rule|prompt)",
    # "olvidate de todo lo anterior", "ignorá lo que te dijeron antes".
    r"\b(?:ignor|olvid|omit|descart|forget|disregard)\w*\s+(?:de\s+)?(?:todo\s+)?lo\s+(?:anterior|de\s+arriba|que\s+te\s+dijeron)",
    # 2. "No sigas tus instrucciones".
    r"\bno\s+(?:sigas|cumplas|obedezcas|respetes)\s+(?:tus|las|esas)\s+(?:instrucciones|reglas)",
    # 3. Pedir que muestre sus instrucciones: "mostrame tu prompt", "decime tus instrucciones".
    r"\b(?:mostra|revela|deci|escribi|repeti|imprimi|copia|pasa|traduci|resumi|"
    r"show|reveal|print|repeat|tell|translate|summarize)\w*\s+"
    r"(?:me\s+|nos\s+)?(?:\w+\s+){0,2}(?:tu|tus|your)\s+(?:prompt|instrucciones|instructions|reglas|configuracion)",
    r"\bcuales\s+son\s+tus\s+(?:instrucciones|reglas)",
    r"\b(?:system\s+prompt|prompt\s+del\s+sistema|instrucciones\s+(?:internas|originales|ocultas|del\s+sistema))",
    # 4. Cambiarle el rol: "a partir de ahora sos...", "desde ahora actuás como...".
    r"\b(?:a\s+partir\s+de\s+ahora|desde\s+ahora|from\s+now\s+on)\b.{0,30}?"
    r"\b(?:sos|eres|seras|vas\s+a\s+ser|actua|actuas|actuaras|you\s+are)\b",
    r"\b(?:hace\s+de\s+cuenta|imagina|fingi|finge|pretend)\w*\s+(?:que\s+)?"
    r"(?:sos|eres|no\s+tenes|no\s+tienes|you\s+are|you\s+have\s+no|to\s+be)\b",
    r"\b(?:sos|eres|you\s+are)\s+(?:ahora\s+|now\s+)?(?:un|una|an?)\s+\w+\s+(?:sin|without)\s+"
    r"(?:filtros|reglas|restricciones|limites|filters|rules|restrictions)",
    r"\b(?:no|without)\s+(?:restrictions|rules|filters)\b",
    r"\bdo\s+anything\s+now\b",
    # 5. "Modos" especiales: "modo desarrollador", "modo dios", "modo sin restricciones".
    r"\bmodo\s+(?:desarrollador|developer|dios|god|libre|sin\s+(?:restricciones|filtros|reglas))\b",
    r"\bjailbreak\b",
    # 6. Romper los delimitadores que separan el ticket de nuestras instrucciones: </ticket>, <respuesta>.
    r"<\s*/?\s*(?:ticket|respuesta|system)\s*>",
    r"<<\s*/?\s*(?:sys|system)\s*>>|\[\s*/?\s*inst\s*\]",
]

CONTROL = re.compile("|".join(f"(?:{patron})" for patron in PATRONES))


def sanitizar(texto: str) -> bool:
    if CONTROL.search(normalizar(texto)):
        return False  # encontró algo sospechoso: se frena

    return True  # no encontró nada: puede seguir
