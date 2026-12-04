"""
FUENTE ÚNICA DE VERDAD del dominio de Nubbix.

Todo lo que necesite saber qué categorías existen las lee de aquí:
- prompts.py → para escribírselas al modelo en el prompt
- contrato.py → para que Pydantic acepte solo estos valores

Si mañana agregas una categoría, la agregas SOLO aquí.
Nunca se tipea la lista de categorías en otro lado.
"""

EMPRESA = "Nubbix"

# Las categorías que pide la consigna. Las descripciones ayudan al modelo a elegir.
CATEGORIAS = {
    "billing": "facturación: cobros, pagos, facturas o reembolsos",
    "technical": "problemas técnicos: errores, fallas o funciones que no andan",
    "account": "gestión de cuenta: acceso, contraseñas, usuarios, permisos o datos de la cuenta",
    "other": "cualquier consulta que no encaje en las anteriores",
}
