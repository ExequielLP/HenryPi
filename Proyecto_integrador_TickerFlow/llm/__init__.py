# La "recepción" del paquete: permite escribir `from llm import Router`
# en lugar de `from llm.router import Router`.
from llm.errores import ErrorCliente, ErrorSistema, TickerFlowError
from llm.esquemas import Prioridad, ResumenTicket
from llm.router import Router
from llm.servicio import ResultadoTicket, resumir_ticket

# Lo que este paquete ofrece públicamente.
__all__ = [
    "Router",
    "resumir_ticket",
    "ResultadoTicket",
    "ResumenTicket",
    "Prioridad",
    "TickerFlowError",
    "ErrorCliente",
    "ErrorSistema",
]
