from dotenv import load_dotenv

# Primero cargamos el .env, ANTES de crear los proveedores,
# porque ellos leen las claves de os.environ.
load_dotenv()

from llm import ErrorCliente, ErrorSistema, Router, resumir_ticket  # noqa: E402

# v3 es la versión que cumple el esquema actual (ResumenTicket, con "confianza").
# v1 y v2 quedan en prompts/ como historia: no piden "confianza", así que no pasarían la validación.
VERSION_PROMPT = "v3"

TICKETS = [
    "Queria saber si tiene descuentos en almacenes",
    "Me cobraron dos veces la suscripción de este mes!!",
    "No puedo iniciar sesión desde ayer, me dice que la contraseña es incorrecta.",
    "",  # ticket vacío: culpa del cliente → 400, sin llamar al modelo
]


def main():
    router = Router(primary="groq", fallback="gemini")

    for ticket in TICKETS:
        print(f"\n- Ticket: {ticket!r}")
        try:
            r = resumir_ticket(router, ticket, version=VERSION_PROMPT)
            print(f"  Resumen:   {r.datos.resumen}")
            print(f"  Prioridad: {r.datos.prioridad}  (confianza {r.datos.confianza:.2f})")
            print(f"  Origen:    prompt {r.prompt_version}, vía {r.proveedor}, {r.intentos} intento(s)")
        except ErrorCliente as e:
            # 400: el pedido está mal. Se le avisa al cliente que lo corrija.
            print(f"  [{e.status_code}] {e}")
        except ErrorSistema as e:
            # 502: falló nuestro lado o el modelo. Se registra y se puede intentar más tarde.
            print(f"  [{e.status_code}] {e}")


if __name__ == "__main__":
    main()
