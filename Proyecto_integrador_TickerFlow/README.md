# TickerFlow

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

# 4. Ejecutar
python main.py
```

## Estructura

```
.
├── main.py              ← punto de entrada: corre todas las versiones del prompt y las compara
├── llm/                 ← todo lo que habla con los modelos
│   ├── base.py          ← Provider: el contrato que cumple todo proveedor
│   ├── groq_provider.py ← adaptador para Groq
│   ├── gemini_provider.py ← adaptador para Gemini
│   ├── router.py        ← elige proveedor, plan B y anota la versión del prompt
│   ├── retry.py         ← reintentos que respetan Retry-After
│   ├── prompts.py       ← carga y renderiza las plantillas de prompts
│   └── __init__.py
├── prompts/             ← prompts versionados (nunca se edita una versión vieja)
│   ├── resumen_v1.txt
│   ├── resumen_v2.txt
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
