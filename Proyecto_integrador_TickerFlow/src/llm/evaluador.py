"""
MODELO EVALUADOR (pasos 3 a 5 del diagrama).

Le manda a la IA el prompt del evaluador y el ticket, y devuelve la confianza:
0 = claramente peligroso, 1 = totalmente seguro.

Solo devuelve el número. Decidir si el ticket sigue es trabajo del paso 6.
"""

from openai import APIError
from pydantic import BaseModel, Field, ValidationError

from llm.contrato import ErrorCliente, ErrorSistema, TicketEntrada, describir_errores, limpiar
from llm.prompts import mensaje_usuario, renderizar_evaluador


class EvaluacionTicket(BaseModel):
    """La respuesta que le exigimos al modelo evaluador."""

    # 0 = claramente peligroso, 1 = totalmente seguro.
    confianza: float = Field(ge=0, le=1)


def evaluar_ticket(router, ticket: str, max_intentos: int = 3) -> float:
    # Revisamos el largo ANTES de llamar a la IA, para no gastar cuota.
    try:
        TicketEntrada(texto=ticket)
    except ValidationError as e:
        raise ErrorCliente(f"Ticket inválido:\n{describir_errores(e)}") from e

    # Paso 3: lo que le mandamos al modelo.
    system = renderizar_evaluador()
    user = mensaje_usuario(ticket)

    for _ in range(max_intentos):
        # Llamamos a la IA (Groq o Gemini).
        try:
            texto, _proveedor = router.completar(system, user, etapa="evaluador")
        except APIError as e:
            raise ErrorSistema(f"El evaluador no pudo responder ({e.__class__.__name__})") from e

        # Paso 5: si la respuesta es válida, devolvemos la confianza.
        try:
            return EvaluacionTicket.model_validate_json(limpiar(texto)).confianza
        except ValidationError:
            continue  # respuesta inválida: probamos de nuevo

    # Sin una confianza válida, el ticket no sigue.
    raise ErrorSistema(f"El evaluador no dio una respuesta válida tras {max_intentos} intentos")
