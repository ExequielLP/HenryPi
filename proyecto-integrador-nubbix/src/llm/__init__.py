# La "recepción" del paquete: permite escribir `from llm import Router`
# en lugar de `from llm.router import Router`.
from llm.contrato import ErrorCliente, ErrorSistema, NubbixError
from llm.router import Router

# Lo que este paquete ofrece públicamente.
__all__ = [
    "Router",
    "NubbixError",
    "ErrorCliente",
    "ErrorSistema",
]
