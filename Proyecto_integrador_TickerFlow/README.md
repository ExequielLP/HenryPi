# Nubbix

Resume y prioriza tickets de soporte usando modelos de IA (Groq y Gemini),
con plan B automático si un proveedor falla y prompts versionados.

## Cómo ejecutarlo

```bash
# 1. Crear y activar el entorno virtual (solo la primera vez)
python3 -m venv .venv
source .venv/bin/activate

# 2. Instalar las librerías
pip install -r requirements.txt

# 3. Crear el archivo .env con tus claves (nunca se sube a git)
#    GROQ_API_KEY=...
#    GEMINI_API_KEY=...

# 4. Ejecutar (usa Groq por defecto)
python src/main.py "Me cobraron dos veces la suscripción"

# También se puede elegir el proveedor principal: groq o gemini
python src/main.py "Me cobraron dos veces la suscripción" --proveedor gemini
```

## Estructura

```
.
├── src/
│   ├── main.py              ← la CLI: recibe el ticket, hace los pasos y muestra el JSON
│   └── llm/
│       ├── sanitizacion.py  ← busca frases sospechosas (entrada y salida)
│       ├── evaluador.py     ← primer modelo evaluador: devuelve la confianza
│       ├── confianza.py     ← decide si la confianza alcanza para seguir
│       ├── contrato.py      ← el contrato (Pydantic), los errores (400 y 502) y la respuesta de soporte validada
│       ├── revisor.py       ← segundo modelo evaluador: aprueba o pide revisión humana
│       ├── dominio.py       ← empresa, categorías y prioridades
│       ├── prompts.py       ← carga los prompts y completa sus variables
│       ├── base.py          ← Provider: el contrato que cumple todo proveedor
│       ├── groq_provider.py ← adaptador para Groq
│       ├── gemini_provider.py ← adaptador para Gemini
│       ├── router.py        ← usa el proveedor elegido y tiene un plan B
│       ├── retry.py         ← reintentos que respetan Retry-After
│       └── servicio.py      ← el resumen anterior (la CLI ya no lo usa)
├── prompts/             ← prompts versionados (nunca se edita una versión vieja)
│   ├── *.yaml           ← los que usa la CLI, y sus versiones anteriores
│   ├── resumen_v*.txt   ← los del resumen anterior
│   └── CHANGELOG.md     ← qué cambió en cada versión, por qué y qué resultado dio
├── requirements.txt
└── .env                 ← claves (ignorado por git)
```

## Bitácora de módulos

Lo que se fue sumando al proyecto en cada módulo del curso.

### L1 — Cómo se llama al modelo
- Conexión a Groq y Gemini con la librería `openai` (API compatible).
- Claves en `.env` cargadas con `python-dotenv`.
- Patrón **Provider / Adapter / Router**: un contrato común, un adaptador por proveedor
  y un router con plan B (fallback).
- **Reintentos** con backoff exponencial que respetan el `Retry-After` del proveedor.
- Salida estructurada: el modelo responde JSON y se convierte en `dict`.

### L2 — Qué se le dice al modelo (context engineering)
- **Prompts versionados** en `prompts/`: un archivo por versión, nunca se edita uno viejo.
- **Plantilla vs. variables**: la plantilla se versiona; `empresa` y `prioridades` se insertan al renderizar.
- Los **4 principios** del system prompt (rol, contexto, tarea, formato) en `v2`.
- Delimitadores `<ticket>` para separar instrucciones del texto del cliente (contra prompt injection).
- **Trazabilidad**: cada resultado indica qué versión del prompt y qué proveedor lo generó.
- `CHANGELOG.md` con qué cambió, por qué y qué resultado se midió.
