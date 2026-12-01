import argparse
import sys

from dotenv import load_dotenv

# Primero cargamos el .env, ANTES de crear los proveedores,
# porque ellos leen las claves de os.environ.
load_dotenv()

from llm import ErrorCliente, ErrorSistema, Router  # noqa: E402
from llm.confianza import evaluar_confianza  # noqa: E402
from llm.contrato import RespuestaSoporte, responder_ticket  # noqa: E402
from llm.evaluador import evaluar_ticket  # noqa: E402
from llm.revisor import revisar_respuesta  # noqa: E402
from llm.sanitizacion import sanitizar  # noqa: E402


def respuesta_segura(answer: str, accion: str) -> RespuestaSoporte:
    """Arma el JSON para un rechazo o un error, con los mismos cuatro campos."""
    # No hay una categoría confirmada: por eso usamos "other" y confidence 0.
    return RespuestaSoporte(answer=answer, confidence=0, category="other", actions=[accion])


def procesar_ticket(ticket: str, proveedor: str) -> RespuestaSoporte:
    """Hace los pasos 1 a 10 del diagrama y devuelve el resultado final."""
    # Pasos 1 y 2: si el ticket tiene algo sospechoso, terminamos acá, sin llamar a la IA.
    if not sanitizar(ticket):
        print("Ticket rechazado: contiene texto sospechoso.", file=sys.stderr)
        return respuesta_segura(
            "No podemos procesar esta consulta de forma automática.",
            "Revisión humana: el ticket contiene texto sospechoso.",
        )

    # El otro proveedor queda como plan B.
    respaldo = "gemini" if proveedor == "groq" else "groq"
    router = Router(primary=proveedor, fallback=respaldo)

    # Pasos 3 a 5: el modelo evaluador devuelve la confianza.
    confianza = evaluar_ticket(router, ticket)
    print(f"Confianza del evaluador: {confianza}", file=sys.stderr)

    # Paso 6: si la confianza es baja, terminamos acá, antes del modelo de soporte.
    if not evaluar_confianza(confianza):
        return respuesta_segura(
            "Un agente debe revisar tu consulta.",
            "Revisión humana: la confianza del evaluador es baja.",
        )

    # Paso 7: el modelo de soporte responde y Pydantic revisa el formato.
    respuesta = responder_ticket(router, ticket)

    # Paso 8: revisamos con la misma función los textos que escribió la IA.
    for texto in [respuesta.answer] + respuesta.actions:
        if not sanitizar(texto):
            print("Respuesta rechazada: contiene texto sospechoso.", file=sys.stderr)
            return respuesta_segura(
                "Un agente debe revisar tu consulta.",
                "Revisión humana: la respuesta propuesta contiene texto sospechoso.",
            )

    # Pasos 9 y 10: el segundo modelo evaluador decide si la respuesta se aprueba.
    revision = revisar_respuesta(router, ticket, respuesta)
    print(f"Revisor: {revision.decision} ({revision.motivo})", file=sys.stderr)

    # Si no la aprueba, no mostramos ese texto: pedimos una revisión humana.
    if revision.decision == "revisar":
        respuesta.answer = "Un agente debe revisar tu consulta."
        respuesta.actions = ["Revisión humana: la respuesta propuesta no fue aprobada."]

    return respuesta


def main() -> int:
    # Leemos lo que se escribe en la terminal después de "python src/main.py".
    parser = argparse.ArgumentParser(description="Clasifica un ticket de soporte y propone una respuesta.")
    parser.add_argument("ticket", help="texto del ticket, entre comillas")
    parser.add_argument(
        "--proveedor",
        choices=["groq", "gemini"],
        default="groq",
        help="proveedor principal; el otro queda como plan B (por defecto: groq)",
    )
    args = parser.parse_args()

    codigo = 0  # 0 = el ticket se procesó (aunque necesite una revisión humana)
    try:
        respuesta = procesar_ticket(args.ticket, args.proveedor)
    except ErrorCliente as e:
        # 400: el pedido está mal. Hay que corregirlo.
        print(f"[{e.status_code}] {e}", file=sys.stderr)
        respuesta = respuesta_segura(
            "No pudimos procesar la consulta. Revisa el texto e inténtalo de nuevo.",
            "Revisar el ticket: está vacío o es demasiado largo.",
        )
        codigo = 1
    except ErrorSistema as e:
        # 502: falló nuestro lado o el modelo. Se puede intentar más tarde.
        print(f"[{e.status_code}] {e}", file=sys.stderr)
        respuesta = respuesta_segura(
            "No pudimos procesar la consulta en este momento.",
            "Revisión humana: falló el sistema y el ticket no se procesó.",
        )
        codigo = 1

    # Paso 11: el JSON se muestra siempre acá. Los avisos y errores van por stderr.
    print(respuesta.model_dump_json(indent=2))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
