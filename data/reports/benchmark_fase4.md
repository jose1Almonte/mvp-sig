# Benchmarking de modelos de lenguaje

Comparación de motores sobre el mismo conjunto de requisitos normativos.
Métricas de costo-efectividad exigidas por el objetivo específico 3.3.c.

| Proveedor | Modelo | Estado | Requisitos | Cumplim. | No cumplim. | Trazab. | Citas verif. | Latencia prom. | Tokens in | Tokens out | Coste USD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini | gemini-3.5-flash-lite | ok | 20 | 65.0% | 35.0% | 80.0% | 89.3% | 7.444s | 2380 | 406 | 0.034619 |
| ollama | gpt-oss:120b-cloud | error | - | - | - | - | - | -s | 0 | 0 | 0 |
| ollama | llama3.2:latest | ok | 20 | 0.0% | 90.0% | 90.0% | 77.3% | 5.84s | 2482 | 365 | 0.0 |
| ollama | llama3.1:8b | ok | 20 | 85.0% | 15.0% | 90.0% | 80.0% | 10.389s | 2472 | 336 | 0.0 |

## Ranking por costo-efectividad

Índice = trazabilidad verificada / (latencia × (1 + coste USD de la corrida)). Como los modelos ejecutados en local tienen coste de API nulo, el factor de coste no altera el orden entre ellos: el ranking mide trazabilidad por segundo de cómputo.

| # | Modelo | Índice costo-efectividad | Trazabilidad | Latencia (s) |
|---|---|---|---|---|
| 1 | ollama/llama3.2:latest | 0.1541 | 90.0% | 5.84 |
| 2 | gemini/gemini-3.5-flash-lite | 0.1039 | 80.0% | 7.444 |
| 3 | ollama/llama3.1:8b | 0.0866 | 90.0% | 10.389 |