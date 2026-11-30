"""
FUENTE ÚNICA DE VERDAD del dominio de TickerFlow.

Todo lo que necesite saber qué prioridades existen las lee de aquí:
- prompts.py → para escribírselas al modelo en el prompt
- (paso 2) la validación con Pydantic → para aceptar solo estos valores

Si mañana agregas "urgente", lo agregas SOLO aquí.
Nunca se tipea la lista de prioridades en otro lado.
"""

EMPRESA = "Nubbix"

PRIORIDADES = {
    "alta": "el cliente no puede usar el servicio o hay dinero en juego",
    "media": "un problema que molesta pero tiene alternativa",
    "baja": "consultas, dudas o pedidos de información",
}

# Las categorías que pide la consigna. Las descripciones ayudan al modelo a elegir.
CATEGORIAS = {
    "billing": "facturación: cobros, pagos, facturas o reembolsos",
    "technical": "problemas técnicos: errores, fallas o funciones que no andan",
    "account": "gestión de cuenta: acceso, contraseñas, usuarios, permisos o datos de la cuenta",
    "other": "cualquier consulta que no encaje en las anteriores",
}
