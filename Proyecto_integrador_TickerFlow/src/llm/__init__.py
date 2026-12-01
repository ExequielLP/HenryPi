# La "recepción" del paquete: permite escribir `from llm import Router`
# en lugar de `from llm.router import Router`.
from llm.contrato import ErrorCliente, ErrorSistema, NubbixError
from llm.router import Router
from llm.servicio import Prioridad, ResultadoTicket, ResumenTicket, resumir_ticket

# Lo que este paquete ofrece públicamente.
__all__ = [
    "Router",
    "resumir_ticket",
    "ResultadoTicket",
    "ResumenTicket",
    "Prioridad",
    "NubbixError",
    "ErrorCliente",
    "ErrorSistema",
]
