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

## Métricas de cada ejecución

Cada llamada a la IA agrega una línea a `data/metrics.jsonl`. El archivo solo crece:
nunca se borra ni se reescribe. Un ticket normal genera 3 líneas, una por etapa.

```json
{"timestamp": "2026-12-02T00:55:59-03:00", "etapa": "soporte", "proveedor": "groq", "modelo": "openai/gpt-oss-120b", "prompt_tokens": 567, "completion_tokens": 286, "total_tokens": 853, "latencia_s": 0.927, "costo_usd": 0.00039017}
```

| Campo | Qué es |
|---|---|
| `timestamp` | Fecha y hora local de la llamada |
| `etapa` | Qué parte del flujo hizo la llamada: `evaluador`, `soporte` o `revisor` |
| `proveedor` y `modelo` | Quién respondió (si falla el principal, aparece el plan B) |
| `prompt_tokens`, `completion_tokens` y `total_tokens` | Tokens de entrada, de salida y la suma, según informa el proveedor |
| `latencia_s` | Segundos que tardó la llamada (sin contar las esperas de los reintentos) |
| `costo_usd` | Costo estimado de la llamada |

**El costo es reproducible.** La API informa los tokens, pero no el precio. El costo se calcula en
`src/llm/metricas.py` con la tabla `PRECIOS`, en USD por millón de tokens:

```
costo = prompt_tokens × precio de entrada + completion_tokens × precio de salida
```

| Modelo | Entrada | Salida | Fuente (consultada el 2026-12-02) |
|---|---:|---:|---|
| `openai/gpt-oss-120b` (Groq) | 0.33 | 0.71 | [console.groq.com](https://console.groq.com/docs/model/openai/gpt-oss-120b) |
| `gemini-3.7-flash` (Google) | 0.75 | 3.75 | [aistudio.google.com/docs/pricing](https://aistudio.google.com/docs/pricing) |

`gemini-3.7-flash` hoy responde con `gemini-3.8-flash`. Su precio es de lanzamiento hasta el 31/12/2026;
desde el 1/1/2027 pasa a 1.50 / 7.50. Las llamadas que fallan no traen tokens y no se registran.

## Evals

Un examen que mide si la app elige bien la categoría. Se corre aparte, cuando se quiere medir:
no se ejecuta al usar la CLI.

```bash
python evals/runner.py                  # usa soporte_v2, la versión que usa la app
python evals/runner.py --version v1     # otra versión del prompt de soporte
```

- **Dataset (`evals/dataset.jsonl`):** 30 tickets escritos a mano, cada uno con su categoría correcta,
  su dificultad y una nota que explica por qué. Hay 8 de `billing`, 8 de `technical`, 7 de `account`
  y 7 de `other`. 19 de los 30 son ambiguos o difíciles: por ejemplo, un ticket que menciona
  "facturas" pero cuyo problema es un botón que no anda. La categoría correcta se fijó antes de correr
  el examen y no se cambia después de ver los resultados.
- **Qué se evalúa:** la IA de soporte (`responder_ticket()` en `src/llm/contrato.py`), que es la que
  decide la categoría. Es el mismo código que usa la CLI.
- **Cómo se corrige:** *exact match*, es decir, la categoría devuelta tiene que ser exactamente
  la esperada. Si la IA falla con un caso, cuenta como error y el examen sigue.
- **Qué informa:** el resultado de cada caso (✔/✘), el score por categoría y el score global.
  Marca con ⚠ las categorías por debajo de un mínimo de 70 %, fijado antes de correr el examen,
  para que un buen promedio no esconda una categoría floja.
- **Dónde se guarda:** `evals/resultados_<versión>.jsonl`, una línea por caso. Se reemplaza cada vez
  que se corre esa versión. Cada llamada también queda registrada en `data/metrics.jsonl`
  con `"etapa": "soporte"`.
- **Costo:** unos USD 0.012 por corrida (30 llamadas a Groq). Es normal ver avisos `[retry]`:
  Groq limita los pedidos por minuto y la app espera lo que indica antes de reintentar.

### Resultados

| Versión | billing | technical | account | other | Total |
|---|---:|---:|---:|---:|---:|
| `soporte_v2` | 8/8 (100 %) | 8/8 (100 %) | 7/7 (100 %) | 5/7 (71 %) | **28/30 (93 %)** |

Corrida del 2026-12-02 con Groq (`openai/gpt-oss-120b`). Costo: USD 0.0117. Latencia promedio: 0.99 s.
Los dos errores (T-026 y T-030) son preguntas sobre cómo funciona el producto que la IA clasificó
como `technical` en lugar de `other`. La app no fija `temperature`, así que los resultados
pueden variar un poco entre corridas.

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
│       ├── router.py        ← usa el proveedor elegido, tiene un plan B y mide cada llamada
│       ├── metricas.py      ← calcula el costo y guarda cada llamada en data/metrics.jsonl
│       ├── retry.py         ← reintentos que respetan Retry-After
│       └── servicio.py      ← el resumen anterior (la CLI ya no lo usa)
├── prompts/             ← prompts versionados (nunca se edita una versión vieja)
│   ├── *.yaml           ← los que usa la CLI, y sus versiones anteriores
│   ├── resumen_v*.txt   ← los del resumen anterior
│   └── CHANGELOG.md     ← qué cambió en cada versión, por qué y qué resultado dio
├── evals/
│   ├── dataset.jsonl    ← 30 tickets con su categoría correcta
│   ├── runner.py        ← corre el examen y muestra el score global y por categoría
│   └── resultados_*.jsonl ← el último resultado de cada versión del prompt
├── data/
│   └── metrics.jsonl    ← tokens, latencia y costo de cada llamada (solo se agregan líneas)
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
