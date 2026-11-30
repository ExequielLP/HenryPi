# CHANGELOG — prompts

> Regla: **nunca se edita una versión anterior**. Cada cambio es un archivo nuevo.
> Cada entrada registra **qué cambió**, **por qué** y **qué resultado se midió**.

## v1 — resumen_v1.txt
- Qué: una sola instrucción con el formato JSON (`resumen` y `prioridad`). Es el prompt original del módulo L1.
- Por qué: línea base, para tener contra qué comparar.
- Resultado: _pendiente (completar cuando tengamos tickets etiquetados)_.

## v2 — resumen_v2.txt
- Qué: los 4 principios (rol, contexto, tarea, formato). Prioridades como variable `{prioridades}`
  con la descripción de cada una, empresa como variable `{empresa}` y delimitadores `<ticket>`.
- Por qué: v1 no explicaba qué significa cada prioridad (el modelo tenía que adivinar el criterio)
  y mezclaba nuestras instrucciones con el texto del cliente (riesgo de prompt injection).
- Resultado: _pendiente_.

## v3 — resumen_v3.txt
- Qué: v2 + campo `confianza` (número entre 0 y 1).
- Por qué: la respuesta se va a validar con Pydantic (`ResumenTicket` en `llm/esquemas.py`),
  que exige `confianza`. Sirve para mandar a revisión humana los tickets donde el modelo duda.
- Resultado: _pendiente_.

## evaluador v1 — evaluador_v1.yaml
- Qué: primer prompt del modelo evaluador. Tiene reglas, etiquetas (`seguro` y `sospechoso`) y restricciones.
  Pide un JSON con `confianza`, un número entre 0 y 1 (1 = totalmente seguro, 0 = claramente peligroso).
  Está en YAML, como pide la consigna.
- Por qué: `sanitizar()` solo detecta las frases de su lista. El evaluador busca detectar también
  intentos escritos con otras palabras. Su confianza se usará para decidir si el ticket sigue (paso 6).
- Resultado: _pendiente (todavía no se probó con la IA)_.
