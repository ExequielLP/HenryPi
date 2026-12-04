"""
La BASE de los proveedores: define qué debe saber hacer cada uno.

Un proveedor hace UNA sola cosa: recibe el system prompt y el mensaje del usuario,
llama a su API y devuelve el TEXTO que respondió el modelo, junto con los TOKENS que usó.
No sabe nada de tickets, versiones de prompt ni validación: de eso se encargan otros archivos, como contrato.py.
"""

from dataclasses import dataclass

# Configuración de TODAS las llamadas a la IA (Groq y Gemini), en un solo lugar.
# Las tres etapas (evaluador, soporte y revisor) tienen una respuesta correcta: no necesitan creatividad.
# Con 0, el mismo ticket da (casi) la misma respuesta, y comparar versiones de prompt en los evals es justo.
TEMPERATURA = 0
# Tope de tokens de SALIDA, para controlar el costo. Es holgado a propósito: gpt-oss-120b razona antes
# de responder y esos tokens cuentan dentro del tope. La etapa que más usó fue soporte (máximo medido: 402);
# con un tope bajo, el JSON se cortaría, sería inválido y se reintentaría (más costo, no menos).
MAX_TOKENS = 1024


@dataclass
class RespuestaLLM:
    """Lo que devuelve cada proveedor: el texto y los tokens que informó la API."""

    texto: str
    prompt_tokens: int  # tokens de entrada: el system prompt + el mensaje del usuario
    completion_tokens: int  # tokens de salida: lo que escribió el modelo
    total_tokens: int  # la suma de los dos


def desde_openai(response) -> RespuestaLLM:
    """Arma la RespuestaLLM con lo que devuelve la librería openai (Groq y Gemini la usan igual)."""
    usage = response.usage  # los tokens que informa el proveedor
    return RespuestaLLM(
        # Si vino sin texto (None), devolvemos "": Pydantic lo rechaza y se vuelve a pedir.
        texto=response.choices[0].message.content or "",
        # Si el proveedor no informó los tokens, ponemos 0 en vez de fallar.
        prompt_tokens=usage.prompt_tokens if usage else 0,
        completion_tokens=usage.completion_tokens if usage else 0,
        total_tokens=usage.total_tokens if usage else 0,
    )


class Provider:
    def completar(self, system: str, user: str) -> RespuestaLLM:
        # Si una clase hija olvida implementar este método, falla con un mensaje claro.
        raise NotImplementedError("Cada proveedor debe implementar completar()")
