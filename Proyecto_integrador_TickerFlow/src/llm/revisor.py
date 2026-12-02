"""
SEGUNDO MODELO EVALUADOR (pasos 9 y 10 del diagrama). Lo llamamos "revisor".

Le manda a la IA el prompt del revisor, el ticket y la respuesta de soporte.
Devuelve su decisión ("aprobar" o "revisar") y el motivo. No cambia la respuesta.
"""

from typing import Literal

from openai import APIError
from pydantic import BaseModel, Field, ValidationError

from llm.contrato import ErrorSistema, RespuestaSoporte, describir_errores, limpiar
from llm.prompts import mensaje_usuario, renderizar_revisor


class RevisionRespuesta(BaseModel):
    """La respuesta que le exigimos al modelo revisor."""

    # Solo se acepta una de estas dos decisiones.
    decision: Literal["aprobar", "revisar"]

    # Por qué tomó esa decisión: no puede estar vacío.
    motivo: str = Field(min_length=1)


def revisar_respuesta(
    router, ticket: str, respuesta: RespuestaSoporte, max_intentos: int = 3
) -> RevisionRespuesta:
    # Paso 9: lo que le mandamos al modelo.
    system_base = renderizar_revisor()
    system = system_base
    user = f"{mensaje_usuario(ticket)}\n<respuesta>{respuesta.model_dump_json()}</respuesta>"

    for _ in range(max_intentos):
        # Llamamos a la IA (Groq o Gemini).
        try:
            texto, _proveedor = router.completar(system, user, etapa="revisor")
        except APIError as e:
            raise ErrorSistema(f"El revisor no pudo responder ({e.__class__.__name__})") from e

        # Paso 10: si la decisión es válida, la devolvemos.
        try:
            return RevisionRespuesta.model_validate_json(limpiar(texto))
        except ValidationError as e:
            # Si no es válida, probamos de nuevo y le decimos a la IA qué estuvo mal.
            system = (
                f"{system_base}\n\n"
                "ATENCIÓN: tu respuesta anterior fue rechazada por estos errores:\n"
                f"{describir_errores(e)}\n"
                "Corrígelos y responde de nuevo SOLO con el JSON pedido."
            )

    # Sin una decisión válida, la respuesta no se muestra.
    raise ErrorSistema(f"El revisor no dio una respuesta válida tras {max_intentos} intentos")
