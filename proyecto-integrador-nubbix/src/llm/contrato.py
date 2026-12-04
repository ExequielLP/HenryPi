"""
CONTRATO (paso 7 del diagrama): de "lo que respondió la IA" (texto) a datos que el sistema puede verificar.

Sigue la organización de contrato.py del repo de referencia (OrbitAir, L3 y L4). Acá está todo junto:
1. El contrato: qué datos se aceptan (Pydantic).
2. Los errores tipados: de quién es la culpa, del cliente (400) o del sistema (502).
3. Las funciones que limpian la respuesta y explican sus errores.
4. La llamada a la IA, que valida la respuesta y reintenta diciendo QUÉ falló.

Diferencia con el repo: allá se usa tool calling. Acá el JSON se pide en el prompt,
de la misma forma para Groq y para Gemini.
"""

from enum import StrEnum

from openai import APIError
from pydantic import BaseModel, Field, ValidationError

from llm.dominio import CATEGORIAS
from llm.prompts import mensaje_usuario, renderizar_soporte

# ---------- 1. El contrato ----------

# Única fuente de verdad: las categorías salen de dominio.py, no se escriben dos veces.
# Son: "billing", "technical", "account" y "other".
Categoria = StrEnum("Categoria", list(CATEGORIAS))


class TicketEntrada(BaseModel):
    """El ticket que nos manda el CLIENTE. Se valida ANTES de gastar una llamada al modelo."""

    # Si no cumple, la culpa es del cliente → ErrorCliente (400).
    texto: str = Field(min_length=1, max_length=2000)


class RespuestaSoporte(BaseModel):
    """El contrato de salida: los cuatro campos que pide la consigna."""

    # La respuesta propuesta para el cliente: no puede estar vacía.
    answer: str = Field(min_length=1)

    # Qué tan seguro está el modelo de la categoría, de 0 a 1.
    confidence: float = Field(ge=0, le=1)

    # Solo se aceptan las etiquetas de CATEGORIAS.
    category: Categoria

    # Entre 1 y 3 acciones sugeridas para el agente humano.
    actions: list[str] = Field(min_length=1, max_length=3)


# ---------- 2. Los errores tipados ----------


class NubbixError(Exception):
    """Madre de todos nuestros errores: sirve para atrapar los dos tipos juntos."""

    status_code = 500


class ErrorCliente(NubbixError):
    """El cliente mandó algo inválido (ticket vacío, demasiado largo...). NO se reintenta."""

    status_code = 400  # Bad Request: el pedido está mal hecho


class ErrorSistema(NubbixError):
    """El modelo no dio una respuesta válida tras agotar los reintentos, o los proveedores fallaron."""

    status_code = 502  # Bad Gateway: el servicio que está detrás de nosotros respondió mal


# ---------- 3. Limpiar la respuesta y explicar los errores ----------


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


# ---------- 4. Llamar a la IA, validar y reintentar ----------


def responder_ticket(router, ticket: str, max_intentos: int = 3, version: str = "v1") -> RespuestaSoporte:
    """Le pide la respuesta al modelo de soporte y solo la devuelve si cumple el contrato."""
    # El ticket llega acá después de pasar sanitizar(), el evaluador y el control de confianza.
    system_base = renderizar_soporte(version)  # qué prompt usar: v1 (zero-shot), v2 (few-shot) o v3 (chain-of-thought)
    system = system_base
    user = mensaje_usuario(ticket)

    for _ in range(max_intentos):
        # Llamamos a la IA (Groq o Gemini).
        try:
            texto, _proveedor = router.completar(system, user, etapa="soporte")
        except APIError as e:
            raise ErrorSistema(f"El modelo de soporte no pudo responder ({e.__class__.__name__})") from e

        # Si la respuesta cumple el contrato, la devolvemos.
        try:
            return RespuestaSoporte.model_validate_json(limpiar(texto))
        except ValidationError as e:
            # Si no lo cumple, probamos de nuevo y le decimos a la IA qué estuvo mal.
            system = (
                f"{system_base}\n\n"
                "ATENCIÓN: tu respuesta anterior fue rechazada por estos errores:\n"
                f"{describir_errores(e)}\n"
                "Corrígelos y responde de nuevo SOLO con el JSON pedido."
            )

    raise ErrorSistema(f"El modelo de soporte no dio una respuesta válida tras {max_intentos} intentos")
