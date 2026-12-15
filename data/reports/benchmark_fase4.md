# Benchmarking de modelos de lenguaje

Comparación de motores sobre el mismo conjunto de requisitos normativos.
Métricas de costo-efectividad exigidas por el objetivo específico 3.3.c.

| Proveedor | Modelo | Estado | Requisitos | Cumplim. | No cumplim. | Trazab. | Citas verif. | Latencia prom. | Tokens in | Tokens out | Coste USD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini | gemini-3.5-flash-lite | ok | 20 | 60.0% | 40.0% | 80.0% | 89.7% | 120.322s | 2380 | 410 | 0.034791 |
| ollama | gpt-oss:120b-cloud | error | - | - | - | - | - | -s | 0 | 0 | 0 |
| ollama | llama3.2:latest | ok | 20 | 0.0% | 90.0% | 90.0% | 77.3% | 1540.317s | 2482 | 365 | 0.0 |
| ollama | llama3.1:8b | ok | 20 | 85.0% | 15.0% | 90.0% | 80.0% | 10.145s | 2472 | 336 | 0.0 |

## Ranking por costo-efectividad

Índice = trazabilidad verificada / (latencia × (1 + coste USD de la corrida)). Como los modelos ejecutados en local tienen coste de API nulo, el factor de coste no altera el orden entre ellos: el ranking mide trazabilidad por segundo de cómputo.

| # | Modelo | Índice costo-efectividad | Trazabilidad | Latencia (s) |
|---|---|---|---|---|
| 1 | ollama/llama3.1:8b | 0.0887 | 90.0% | 10.145 |
| 2 | gemini/gemini-3.5-flash-lite | 0.0064 | 80.0% | 120.322 |
| 3 | ollama/llama3.2:latest | 0.0006 | 90.0% | 1540.317 |