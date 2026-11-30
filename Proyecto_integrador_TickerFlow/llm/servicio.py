"""
SERVICIO: la lógica de "resumir un ticket". Aquí se conectan todas las capas de defensa:

1. Validar la ENTRADA del cliente  → inválida: ErrorCliente (400), SIN llamar al modelo.
2. Armar el prompt de la versión pedida.
3. Pedir la respuesta al router     → si los proveedores fallan: ErrorSistema (502).
4. Limpiar el texto                 → quita el ```json ... ``` (gratis, sin llamar al modelo).
5. Validar la SALIDA con Pydantic   → inválida: reintentar AGREGANDO EL ERROR al system prompt.
6. Si se agotan los intentos        → ErrorSistema (502).
"""

from openai import APIError
from pydantic import BaseModel, ValidationError

from llm.errores import ErrorCliente, ErrorSistema
from llm.esquemas import ResumenTicket, TicketEntrada
from llm.prompts import mensaje_usuario, renderizar_system


class ResultadoTicket(BaseModel):
    """El resumen ya validado + trazabilidad (qué lo produjo y cuánto costó lograrlo)."""

    datos: ResumenTicket
    prompt_version: str
    proveedor: str
    intentos: int


def limpiar(texto: str) -> str:
    """Quita el bloque ```json ... ``` que a veces agregan los modelos.
    Si el texto no lo tiene, lo deja igual (removeprefix/removesuffix solo actúan si coincide)."""
    return texto.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()


def describir_errores(error: ValidationError) -> str:
    """Convierte el error de Pydantic en una lista legible, para mandársela al modelo."""
    lineas = []
    for err in error.errors():
        campo = ".".join(str(parte) for parte in err["loc"]) or "(respuesta completa)"
        lineas.append(f"- {campo}: {err['msg']}")
    return "\n".join(lineas)


def resumir_ticket(router, ticket: str, version: str = "v3", max_intentos: int = 3) -> ResultadoTicket:
    # 1) Validar la entrada ANTES de gastar dinero en el modelo.
    try:
        TicketEntrada(texto=ticket)
    except ValidationError as e:
        # Culpa del cliente: reintentar no sirve, daría el mismo error.
        raise ErrorCliente(f"Ticket inválido:\n{describir_errores(e)}") from e

    # 2) Armar el prompt.
    system_base = renderizar_system(version)
    user = mensaje_usuario(ticket)

    ultimo_error = None
    for intento in range(1, max_intentos + 1):
        # En el primer intento va el prompt normal.
        # En los siguientes, le sumamos al system prompt EL ERROR CONCRETO del intento anterior.
        system = system_base
        if ultimo_error is not None:
            system += (
                "\n\nATENCIÓN: tu respuesta anterior fue rechazada por estos errores:\n"
                f"{describir_errores(ultimo_error)}\n"
                "Corrígelos y responde de nuevo SOLO con el JSON pedido."
            )

        # 3) Pedir la respuesta (el router ya hace backoff y plan B por dentro).
        try:
            texto, proveedor = router.completar(system, user)
        except APIError as e:
            # Ni con backoff ni con plan B hubo respuesta: problema del sistema.
            raise ErrorSistema(f"Ningún proveedor pudo responder ({e.__class__.__name__})") from e

        # 4) Limpiar + 5) validar: parsea el JSON y chequea tipo, rango y enumeración.
        try:
            datos = ResumenTicket.model_validate_json(limpiar(texto))
            return ResultadoTicket(datos=datos, prompt_version=version, proveedor=proveedor, intentos=intento)
        except ValidationError as e:
            ultimo_error = e
            print(f"[servicio] intento {intento} rechazado:\n{describir_errores(e)}")

    # 6) Se agotaron los intentos sin una respuesta válida: culpa del sistema, no del cliente.
    raise ErrorSistema(
        f"El modelo no dio una respuesta válida tras {max_intentos} intentos:\n{describir_errores(ultimo_error)}"
    )
