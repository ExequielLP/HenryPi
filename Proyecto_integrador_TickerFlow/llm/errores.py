"""
ERRORES TIPADOS: cada tipo de error es una clase propia, con su código HTTP.

Quien use TickerFlow puede distinguirlos:
    except ErrorCliente  → el pedido estaba mal: corregirlo (reintentar no sirve)
    except ErrorSistema  → falló nuestro lado o el modelo: intentar más tarde
    except TickerFlowError → atrapa los dos (gracias a la herencia)
"""


class TickerFlowError(Exception):
    """Madre de todos nuestros errores."""

    status_code = 500


class ErrorCliente(TickerFlowError):
    """El cliente mandó algo inválido (ticket vacío, demasiado largo...). NO se reintenta."""

    status_code = 400  # Bad Request: el pedido está mal hecho


class ErrorSistema(TickerFlowError):
    """El modelo no dio una respuesta válida tras agotar los reintentos, o los proveedores fallaron."""

    status_code = 502  # Bad Gateway: el servicio que está detrás de nosotros respondió mal
