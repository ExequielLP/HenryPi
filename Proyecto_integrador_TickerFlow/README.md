# Nubbix

Resume y prioriza tickets de soporte usando modelos de IA (Groq y Gemini),
con plan B automático si un proveedor falla y prompts versionados.

## Instalación

### Requisitos
- **Python 3.11 o más nuevo** (se probó con 3.12).
- Una clave de **Groq** ([console.groq.com/keys](https://console.groq.com/keys)) y una de **Gemini**
  ([aistudio.google.com/apikey](https://aistudio.google.com/apikey)). Las dos son obligatorias:
  un proveedor es el principal y el otro, el plan B.

### Pasos

```bash
# 1. Descargar el repositorio y entrar a la carpeta del proyecto
git clone https://github.com/ExequielLP/HenryPi.git
cd HenryPi/Proyecto_integrador_TickerFlow

# 2. Crear y activar el entorno virtual
python3 -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate

# 3. Instalar las librerías
pip install -r requirements.txt

# 4. Crear el .env a partir del ejemplo y completar las dos claves
cp .env.example .env             # en Windows: copy .env.example .env
```

El `.env` tiene claves reales: está en `.gitignore` y nunca se sube.
El entorno virtual se activa de nuevo en cada terminal nueva.

## Uso

```bash
# Usa Groq como principal y Gemini como plan B
python src/main.py "Me cobraron dos veces la suscripción"

# Para elegir el proveedor principal: groq o gemini
python src/main.py "Me cobraron dos veces la suscripción" --proveedor gemini

# Ayuda
python src/main.py --help
```

La salida (stdout) es solo un JSON con cuatro campos. Los avisos y errores van por stderr.

```json
{
  "answer": "respuesta propuesta para el cliente",
  "confidence": 0.97,
  "category": "billing",
  "actions": ["acción sugerida para el agente humano"]
}
```

- `category` es una de: `billing`, `technical`, `account` u `other`.
- `confidence` va de 0 a 1: qué tan seguro está el modelo de la categoría.
- Si el ticket es sospechoso, la confianza es baja o el revisor no aprueba la respuesta,
  `answer` y `actions` piden una revisión humana.
- Las respuestas las genera una IA: el texto puede cambiar entre una ejecución y otra.

| Código de salida | Significado |
|---|---|
| `0` | El ticket se procesó (aunque necesite revisión humana) |
| `1` | Error: ticket vacío o de más de 2000 caracteres (400), o fallaron los proveedores (502). También devuelve el JSON |
| `2` | Uso incorrecto de la CLI (por ejemplo, falta el ticket). No devuelve JSON |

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
├── .env.example         ← modelo del .env, sin claves reales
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
