# Costo-efectividad de los modelos de lenguaje

Diagnóstico completo = **154 requisitos normativos** (catálogo vigente).

Consumo de referencia medido en local: **2445 tokens de entrada** y **371 de salida por requisito**.

Las filas marcadas *ejecutado* son mediciones reales del sistema demostrativo. Las marcadas *no ejecutado* son **estimaciones**: se aplica el precio de referencia del modelo al mismo consumo de tokens medido en local, ya que el prompt es idéntico para todos los modelos.

| Modelo | Vía | Familia | Estado | Trazabilidad | Latencia (s) | Tokens in | Tokens out | Coste diagnosis (USD) | USD / 1000 req. |
|---|---|---|---|---|---|---|---|---|---|
| Gemini 3.5 Flash-Lite | gemini/gemini-3.5-flash-lite | comercial | ejecutado | 80.0% | 120.3 | 2381 | 410 | 0.2679 | 1.740 |
| Llama 3.2 | ollama/llama3.2:latest | abierta | ejecutado | 90.0% | 1540.3 | 2482 | 366 | 0.0000 | 0.000 |
| Llama 3.1 8B | ollama/llama3.1:8b | abierta | ejecutado | 90.0% | 10.1 | 2472 | 337 | 0.0000 | 0.000 |
| GPT-OSS 120B | ollama/gpt-oss:120b-cloud | abierta | no ejecutado | - | - | - | - | 0.0000 | 0.000 |
| DeepSeek-V3 | ollama/deepseek-v3 | abierta | no ejecutado | - | - | - | - | 0.1645 | 1.068 |
| Mistral Large 2 | ollama/mistral-large | abierta | no ejecutado | - | - | - | - | 1.0958 | 7.116 |
| Gemini 2.5 Flash-Lite | gemini/gemini-2.5-flash-lite | comercial | no ejecutado | - | - | - | - | 0.0605 | 0.393 |
| Gemini 2.5 Flash | gemini/gemini-2.5-flash | comercial | no ejecutado | - | - | - | - | 0.2558 | 1.661 |
| GPT-4o mini | openai/gpt-4o-mini | comercial | no ejecutado | - | - | - | - | 0.0908 | 0.589 |
| GPT-4o | openai/gpt-4o | comercial | no ejecutado | - | - | - | - | 1.5126 | 9.822 |
| Claude 3.5 Sonnet | anthropic/claude-3-5-sonnet-latest | comercial | no ejecutado | - | - | - | - | 1.9865 | 12.899 |
| Claude 3 Opus | anthropic/claude-3-opus-20240229 | comercial | no ejecutado | - | - | - | - | 9.9326 | 64.497 |

## Notas

- **Gemini 3.5 Flash-Lite**: Reemplazo operativo oficial de Gemini 2.5 Flash-Lite en Google AI Studio; disponible en Venezuela con nivel gratuito.
- **Llama 3.2**: Ejecutado en local; el coste es el del equipo, no de API.
- **Llama 3.1 8B**: Ejecutado en local sin costo de API.
- **GPT-OSS 120B**: Estimado con el consumo de tokens medido en local. Pesos abiertos (Apache 2.0) servido por Ollama Cloud; sujeto a disponibilidad regional. Motivo de no ejecución: Fallo en nube Ollama en primer requisito: RuntimeError: Error HTTP 402 al llamar a http://127.0.0.1:11434/api/chat: 402 Client Error: Payment Required for url: http://127.0.0.1:11434/api/chat.
- **DeepSeek-V3**: Estimado con el consumo de tokens medido en local. 671B parámetros: referencia teórica (requiere GPU dedicada o API paga).
- **Mistral Large 2**: Estimado con el consumo de tokens medido en local. 123B parámetros: referencia teórica (requiere GPU dedicada o API paga).
- **Gemini 2.5 Flash-Lite**: Estimado con el consumo de tokens medido en local. Referencia histórica Fase 3.3; retirada para cuentas nuevas por Google (reemplazada por Gemini 3.5 Flash-Lite).
- **GPT-4o mini**: Estimado con el consumo de tokens medido en local. Referencia económica teórica; API comercial con restricción regional en Venezuela.

## Conclusión

Los 2 modelos ejecutados en el equipo tienen **coste de API nulo** y atacan el requisito de diagnóstico sin salida a internet; su límite es la calidad del veredicto y la latencia.
Los modelos comerciales estiman el diagnóstico completo de 154 requisitos entre **0.06 USD** (Gemini 2.5 Flash-Lite) y **9.93 USD** (Claude 3 Opus), con un máximo de 64.50 USD por cada 1000 requisitos diagnosticados. Sólo se justifican si el veredicto que producen es sustantivamente mejor: dato que este sistema demostrativo deja medido y no supuesto.