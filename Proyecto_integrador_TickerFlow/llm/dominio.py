"""
FUENTE ÚNICA DE VERDAD del dominio de TickerFlow.

Todo lo que necesite saber qué prioridades existen las lee de aquí:
- prompts.py → para escribírselas al modelo en el prompt
- (paso 2) la validación con Pydantic → para aceptar solo estos valores

Si mañana agregas "urgente", lo agregas SOLO aquí.
Nunca se tipea la lista de prioridades en otro lado.
"""

EMPRESA = "TickerFlow"

PRIORIDADES = {
    "alta": "el cliente no puede usar el servicio o hay dinero en juego",
    "media": "un problema que molesta pero tiene alternativa",
    "baja": "consultas, dudas o pedidos de información",
}
