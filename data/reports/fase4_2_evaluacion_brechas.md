# Evaluacion de Fase 4.2 sobre muestra estratificada IPM (20 requisitos)

- Recuperacion vectorial promedio (RNF-01): 944.0 ms (mediana 420.02 ms).

| Modelo | Estado | VP (11) | FN | VN (9) | FP | Sensibilidad | Especificidad | Exact. bin. | Trazab. R-01 | Latencia (s) | Costo corrida (USD) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini/gemini-3.5-flash-lite | ok | 10 | 1 | 5 | 4 | 90.9% | 55.6% | 75.0% | 80.0% | 120.32 | 0.034791 |
| ollama/gpt-oss:120b-cloud | error_nube (Fallo en nube Ollama en primer requisito: RuntimeError: Error HTTP 402 al llamar a http://127.0.0.1:11434/api/chat: 402 Client Error: Payment Required for url: http://127.0.0.1:11434/api/chat) | - | - | - | - | - | - | - | - | - | - |
| ollama/llama3.2:latest | ok | 10 | 1 | 1 | 8 | 90.9% | 11.1% | 55.0% | 90.0% | 1540.32 | 0.000000 |
| ollama/llama3.1:8b | ok | 2 | 9 | 7 | 2 | 18.2% | 77.8% | 45.0% | 90.0% | 10.14 | 0.000000 |