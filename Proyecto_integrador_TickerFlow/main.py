import argparse
import sys

from dotenv import load_dotenv

# Primero cargamos el .env, ANTES de crear los proveedores,
# porque ellos leen las claves de os.environ.
load_dotenv()

from llm import ErrorCliente, ErrorSistema, Router  # noqa: E402
from llm.confianza import evaluar_confianza  # noqa: E402
from llm.evaluador import evaluar_ticket  # noqa: E402
from llm.revisor import revisar_respuesta  # noqa: E402
from llm.sanitizacion import sanitizar  # noqa: E402
from llm.soporte import responder_ticket  # noqa: E402


def main():
    # Leemos lo que se escribe en la terminal después de "python main.py".
    parser = argparse.ArgumentParser(description="Clasifica un ticket de soporte y propone una respuesta.")
    parser.add_argument("ticket", help="texto del ticket, entre comillas")
    args = parser.parse_args()
    ticket = args.ticket

    # Si el ticket tiene algo sospechoso, terminamos acá, sin llamar a la IA.
    if not sanitizar(ticket):
        print("Ticket rechazado: contiene texto sospechoso.")
        return

    router = Router(primary="groq", fallback="gemini")

    try:
        # Pasos 3 a 5: el modelo evaluador devuelve la confianza.
        # La mostramos por stderr, para no mezclarla con el JSON.
        confianza = evaluar_ticket(router, ticket)
        print(f"Confianza del evaluador: {confianza}", file=sys.stderr)

        # Paso 6: si la confianza es baja, terminamos acá, antes del modelo de soporte.
        if not evaluar_confianza(confianza):
            print("El ticket necesita revisión humana: la confianza es baja.")
            return

        # Paso 7: el modelo de soporte responde y Pydantic revisa el formato.
        respuesta = responder_ticket(router, ticket)

        # Paso 8: revisamos con la misma función los textos que escribió la IA.
        for texto in [respuesta.answer] + respuesta.actions:
            if not sanitizar(texto):
                print("La respuesta necesita revisión humana: contiene texto sospechoso.")
                return

        # Pasos 9 y 10: el segundo modelo evaluador decide si la respuesta se aprueba.
        revision = revisar_respuesta(router, ticket, respuesta)
        print(f"Revisor: {revision.decision} ({revision.motivo})", file=sys.stderr)

        # Si no la aprueba, no mostramos ese texto: pedimos una revisión humana.
        if revision.decision == "revisar":
            respuesta.answer = "Un agente debe revisar tu consulta."
            respuesta.actions = ["Revisión humana: la respuesta propuesta no fue aprobada."]

        # Paso 11: mostramos el resultado final en JSON para que otro programa pueda leerlo.
        print(respuesta.model_dump_json(indent=2))
    except ErrorCliente as e:
        # 400: el pedido está mal. Se le avisa al cliente que lo corrija.
        print(f"  [{e.status_code}] {e}")
    except ErrorSistema as e:
        # 502: falló nuestro lado o el modelo. Se registra y se puede intentar más tarde.
        print(f"  [{e.status_code}] {e}")


if __name__ == "__main__":
    main()
