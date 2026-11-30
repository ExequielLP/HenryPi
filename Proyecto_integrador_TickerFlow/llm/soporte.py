"""
MODELO DE SOPORTE (paso 7 del diagrama).

Le manda a la IA el prompt de soporte y el ticket, revisa la respuesta con Pydantic
y devuelve los cuatro campos: answer, confidence, category y actions.

El ticket llega acá después de pasar sanitizar(), el evaluador y el control de confianza.
Sanitizar la respuesta es trabajo del paso 8.
"""

from openai import APIError
from pydantic import ValidationError

from llm.errores import ErrorSistema
from llm.esquemas import RespuestaSoporte
from llm.prompts import mensaje_usuario, renderizar_soporte
from llm.servicio import describir_errores, limpiar


def responder_ticket(router, ticket: str, max_intentos: int = 3) -> RespuestaSoporte:
    # Lo que le mandamos al modelo.
    system_base = renderizar_soporte()
    system = system_base
    user = mensaje_usuario(ticket)

    for _ in range(max_intentos):
        # Llamamos a la IA (Groq o Gemini).
        try:
            texto, _proveedor = router.completar(system, user)
        except APIError as e:
            raise ErrorSistema(f"El modelo de soporte no pudo responder ({e.__class__.__name__})") from e

        # Si la respuesta es válida, la devolvemos.
        try:
            return RespuestaSoporte.model_validate_json(limpiar(texto))
        except ValidationError as e:
            # Si no es válida, probamos de nuevo y le decimos a la IA qué estuvo mal.
            system = (
                f"{system_base}\n\n"
                "ATENCIÓN: tu respuesta anterior fue rechazada por estos errores:\n"
                f"{describir_errores(e)}\n"
                "Corrígelos y responde de nuevo SOLO con el JSON pedido."
            )

    raise ErrorSistema(f"El modelo de soporte no dio una respuesta válida tras {max_intentos} intentos")
