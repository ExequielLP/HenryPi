"""
El CONTRATO: define qué debe saber hacer todo proveedor de IA.

Un proveedor hace UNA sola cosa: recibe el system prompt y el mensaje del usuario,
llama a su API y devuelve el TEXTO que respondió el modelo.
No sabe nada de tickets, versiones de prompt ni validación: eso vive en servicio.py.
"""


class Provider:
    def completar(self, system: str, user: str) -> str:
        # Si una clase hija olvida implementar este método, falla con un mensaje claro.
        raise NotImplementedError("Cada proveedor debe implementar completar()")
