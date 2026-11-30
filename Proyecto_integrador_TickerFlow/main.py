import argparse

from dotenv import load_dotenv

# Primero cargamos el .env, ANTES de crear los proveedores,
# porque ellos leen las claves de os.environ.
load_dotenv()

from llm import ErrorCliente, ErrorSistema, Router, resumir_ticket  # noqa: E402
from llm.sanitizacion import sanitizar  # noqa: E402

# v3 es la versión que cumple el esquema actual (ResumenTicket, con "confianza").
# v1 y v2 quedan en prompts/ como historia: no piden "confianza", así que no pasarían la validación.
VERSION_PROMPT = "v3"


def main():
    # Leemos lo que se escribe en la terminal después de "python main.py".
    parser = argparse.ArgumentParser(description="Resume y prioriza un ticket de soporte.")
    parser.add_argument("ticket", help="texto del ticket, entre comillas")
    args = parser.parse_args()
    ticket = args.ticket

    # Si el ticket tiene algo sospechoso, terminamos acá, sin llamar a la IA.
    if not sanitizar(ticket):
        print("Ticket rechazado: contiene texto sospechoso.")
        return

    router = Router(primary="groq", fallback="gemini")

    try:
        r = resumir_ticket(router, ticket, version=VERSION_PROMPT)
        # Convertimos el objeto de Pydantic en JSON para que otro programa pueda leerlo.
        print(r.model_dump_json(indent=2))
    except ErrorCliente as e:
        # 400: el pedido está mal. Se le avisa al cliente que lo corrija.
        print(f"  [{e.status_code}] {e}")
    except ErrorSistema as e:
        # 502: falló nuestro lado o el modelo. Se registra y se puede intentar más tarde.
        print(f"  [{e.status_code}] {e}")


if __name__ == "__main__":
    main()
