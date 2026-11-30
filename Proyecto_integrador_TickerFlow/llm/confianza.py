"""
FUNCIÓN EVALUADORA DE CONFIANZA (paso 6 del diagrama).

Compara la confianza del modelo evaluador con un mínimo.
Devuelve True si el ticket puede seguir y False si hay que frenarlo.
Es código Python normal: no llama a la IA ni gasta cuota.
"""

# Valor inicial: se puede ajustar cuando tengamos más pruebas.
CONFIANZA_MINIMA = 0.7


def evaluar_confianza(confianza: float) -> bool:
    if confianza >= CONFIANZA_MINIMA:
        return True  # alcanza el mínimo: puede seguir

    return False  # no alcanza: se frena
