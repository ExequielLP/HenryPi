"""
ESQUEMAS: la forma que debe tener cada dato, definida con Pydantic.

Pydantic es la herramienta; este archivo es donde guardamos las formas.
Si un dato no cumple, Pydantic lanza ValidationError diciendo qué campo falló y por qué.
"""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field

from llm.dominio import CATEGORIAS, PRIORIDADES

# ENUMERACIÓN derivada de la fuente única de verdad.
# list(PRIORIDADES) da las claves del dict: ["alta", "media", "baja"].
# No las tipeamos: si agregas "urgente" en dominio.py, aparece aquí sola.
Prioridad = StrEnum("Prioridad", list(PRIORIDADES))

# Lo mismo con las categorías: "billing", "technical", "account" y "other".
Categoria = StrEnum("Categoria", list(CATEGORIAS))


class TicketEntrada(BaseModel):
    """El ticket que nos manda el CLIENTE. Se valida ANTES de gastar una llamada al modelo."""

    # Si no cumple, la culpa es del cliente → ErrorCliente (400).
    texto: str = Field(min_length=1, max_length=2000)


class ResumenTicket(BaseModel):
    """La respuesta que le exigimos al modelo de IA."""

    # TIPO (texto) + RANGO de longitud: entre 3 y 200 caracteres.
    resumen: str = Field(min_length=3, max_length=200)

    # ENUMERACIÓN: solo se aceptan los valores de Prioridad.
    prioridad: Prioridad

    # TIPO (número) + RANGO: ge = mayor o igual, le = menor o igual.
    confianza: float = Field(ge=0, le=1)


class EvaluacionTicket(BaseModel):
    """La respuesta que le exigimos al modelo evaluador."""

    # 0 = claramente peligroso, 1 = totalmente seguro.
    confianza: float = Field(ge=0, le=1)


class RespuestaSoporte(BaseModel):
    """La respuesta que le exigimos al modelo de soporte (los campos que pide la consigna)."""

    # La respuesta propuesta para el cliente: no puede estar vacía.
    answer: str = Field(min_length=1)

    # Qué tan seguro está el modelo de la categoría, de 0 a 1.
    confidence: float = Field(ge=0, le=1)

    # Solo se aceptan las etiquetas de CATEGORIAS.
    category: Categoria

    # Entre 1 y 3 acciones sugeridas para el agente humano.
    actions: list[str] = Field(min_length=1, max_length=3)


class RevisionRespuesta(BaseModel):
    """La respuesta que le exigimos al modelo revisor."""

    # Solo se acepta una de estas dos decisiones.
    decision: Literal["aprobar", "revisar"]

    # Por qué tomó esa decisión: no puede estar vacío.
    motivo: str = Field(min_length=1)
