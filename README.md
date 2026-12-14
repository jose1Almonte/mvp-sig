# Sistema demostrativo · Diagnóstico inteligente de Sistemas Integrados de Gestión (SIG)

> Sistema de diagnóstico de cumplimiento normativo **ISO 9001:2015 / ISO 14001:2015 /
> ISO 45001:2018** basado en **IA generativa + RAG**, con **matriz de trazabilidad
> requisito -> evidencia verificada**.

Demostración funcional de la propuesta de tesis *"Propuesta de un sistema inteligente para
el diagnóstico de sistemas integrados de gestión (SIG) basados en normas ISO"* (José
Almonte, Unimet). El sistema demostrativo materializa la arquitectura diseñada en la
Fase 3.3 y construida en la Fase 3.4: **Llama 3.1 8B vía Ollama** o **Google Gemini API
(`gemini-3.5-flash-lite`)**, **ChromaDB**, **RAG**, **FastAPI**, **Streamlit** y flujo
de automatización en **n8n**.

> **[`DOCUMENTACION.md`](DOCUMENTACION.md)**: guía operativa completa con instalación,
> configuración, flujo de ejecución paso a paso, **cómo ejecutar las pruebas**,
> referencia de la API y solución de problemas.

---

## 1. La idea en una frase

Se ingestan las tres normas ISO y la documentación de la organización; se **recupera** la
evidencia relevante para cada requisito normativo; un LLM emite un **veredicto de
cumplimiento con cita textual**; y, como aporte metodológico central, **cada cita se
re-verifica contra el fragmento recuperado** (`R-01`). Si la evidencia declarada no
existe, el veredicto de cumplimiento **se degrada**. Ese es el control de *grounding* que
distingue a este sistema demostrativo de una simple consulta a un LLM.

```text
                    +--------------+
   Normas ISO  ---> |  Corpus de   | -+
   (3 JSON semilla) |  requisitos  |  |      +----------------+
                    +--------------+  +----> |    ChromaDB    |
                                      |      |  2 colecciones |
   Documentación -> [ Extracción ] ---+      +-------+--------+
   (nativo /        [ Limpieza   ]                   |
    Docling opc.)   [ Tablas     ]                   | búsqueda semántica
                    [ Segmentac. ]  +----------------+
                                    v
                              +-----------+    prompt con    +--------------+
                              |    LLM    | <-- contexto --- |  Requisito   |
                              | (Ollama / |                  |  normativo   |
                              |  Gemini / |                  +--------------+
                              |  Cloud)   |
                              +-----+-----+
                                    | veredicto + citas
                                    v
                    +---------------------------------------+
                    |  VERIFICACIÓN DE TRAZABILIDAD (R-01)  |
                    |  ¿La cita existe en el fragmento?     |
                    |   SÍ -> se sostiene el veredicto      |
                    |   NO -> CUMPLE_PARCIAL / NO_CUMPLE    |
                    +---------------+-----------------------+
                                    v
              Matriz de trazabilidad (CSV, JSON, HTML) · 29 KPIs · Métricas
                                    |
                                    v
                    +---------------------------------------+
                    |  ORQUESTADOR n8n (Fase 3.4.b, R-03)   |
                    |  flujo de 5 nodos: Webhook -> API ->  |
                    |  bifurcación NO_CUMPLE / PARCIAL      |
                    +---------------------------------------+
```

### Orquestación externa (`n8n`)

El anteproyecto define el flujo de trabajo como *"gestionado mediante un orquestador (ej.
n8n)"* y la Fase 3.4.b integra el módulo de pre-procesamiento mediante una plataforma de
automatización. El sistema demostrativo lo materializa en dos sentidos:

| Sentido | Pieza | Uso |
|---|---|---|
| `n8n` **conduce** el flujo | `workflows/diagnostico_sig_n8n.json` | Flujo importable de 5 nodos: Webhook -> `POST /diagnostico` -> bifurcación por `NO_CUMPLE` (`R-03`) y `CUMPLE_PARCIAL` -> trazabilidad / respuesta |
| El sistema **notifica** a `n8n` | `mvp_sig/integrations/n8n.py` + `N8N_WEBHOOK` | Al terminar, publica el informe (veredicto, evidencia, trazabilidad) para encadenar alertas o tablero |

La notificación es *best-effort*: si el orquestador no está disponible, el diagnóstico se
conserva íntegro y solo queda registrado el aviso. `python run.py n8n` muestra el estado.

---

## 2. Estructura del proyecto

```text
mvp-sig/
├── README.md                     # arquitectura, resultados verificados y limitaciones
├── DOCUMENTACION.md              # guía operativa: instalación, ejecución y pruebas
├── run.py                        # CLI: estado, ingesta, evidencia, diagnóstico, matriz,
│                                 #      kpis, metricas, benchmark, n8n, api, ui
├── requirements.txt
├── .env.example
├── pytest.ini
├── data/
│   ├── seed/iso_fragments/       # fragmentos pre-segmentados de las 3 normas (semilla)
│   ├── storage/chroma/           # base vectorial persistente
│   ├── catalog/                  # catálogo documental + exclusiones persistentes
│   ├── evidencias_manuales/      # evidencia registrada a mano (auditable en disco)
│   └── reports/                  # informes exportados (CSV / JSON / HTML / MD)
├── mvp_sig/
│   ├── settings.py               # configuración central (normas, IPM, modelos, Gemini)
│   ├── pipeline.py               # orquestador end-to-end (equivalente al flujo n8n)
│   ├── knowledge/
│   │   ├── requirements.py       # segmentación por cláusula + corpus de requisitos
│   │   ├── coherencia.py         # métrica de coherencia cláusula-texto (A a F)
│   │   ├── arbol_oficial.py      # árbol canónico extraído de los PDF oficiales (F)
│   │   ├── vectorstore.py        # ChromaDB: colecciones y búsqueda con filtro de ámbito
│   │   └── embeddings.py         # Ollama (mxbai, nomic, bge-m3) + respaldo HashEmbeddings
│   ├── ingestion/
│   │   ├── extractors.py         # nativo (pypdf/docx/openpyxl/xlrd) + Docling opcional
│   │   ├── cleaner.py            # limpieza, detección de pies, limpieza de tablas, citas
│   │   ├── catalog.py            # clasificación de ámbitos, tipo_documento, id/clave, SHA-256
│   │   └── manual.py             # registro de evidencia manual (texto pegado / archivo)
│   ├── diagnosis/
│   │   ├── engine.py             # motor de diagnóstico + verificación de trazabilidad (R-01)
│   │   ├── prompts.py            # contrato de salida JSON del auditor LLM
│   │   ├── traceability.py       # matriz de trazabilidad (CSV / JSON / HTML)
│   │   └── kpis.py               # catálogo curado de 29 KPIs (IPM + gobernanza) + derivados 9.1
│   ├── llm/provider.py           # Ollama · Google Gemini · OpenAI · Anthropic · OpenRouter
│   ├── evaluation/
│   │   ├── goldset.py            # 20 casos de referencia sobre el corpus piloto IPM
│   │   ├── metrics.py            # P@k, R@k, MRR, nDCG (nivel fragmento y documento)
│   │   ├── benchmark.py          # comparación de modelos
│   │   └── costos.py             # tarifas de referencia, costo-efectividad y disponibilidad VE
│   ├── integrations/n8n.py       # cliente del orquestador n8n + validación del flujo
│   ├── api/                      # API REST (FastAPI)
│   └── ui/                       # interfaz web (Streamlit, 6 pestañas)
├── workflows/
│   └── diagnostico_sig_n8n.json  # flujo de n8n importable (5 nodos, Fase 3.4.b)
├── scripts/
│   ├── medir_coherencia.py       # CLI de la métrica de coherencia
│   ├── generar_arbol_oficial.py  # extrae el árbol canónico de los PDF oficiales
│   ├── verificar_semilla_vs_oficial.py
│   ├── experimento_recuperacion.py  # sensibilidad a k y recuperación híbrida (Fase 4)
│   ├── experimento_bd_vectorial.py  # latencia y filtrado: ChromaDB vs Qdrant (Fase 4)
│   └── experimento_embeddings.py    # mxbai-embed-large vs nomic-embed-text vs bge-m3 (Fase 4)
└── tests/                        # 363 pruebas unitarias, sin dependencia de Ollama ni de red
```

---

## 3. Requisitos previos

1. **Python 3.10+** (probado en `3.13.14`).
2. **Ollama** con el modelo de chat y el de embeddings local:

```bash
ollama pull llama3.1:8b
ollama pull mxbai-embed-large
ollama serve
```

Para la comparación experimental de embeddings prevista en la Fase 4 pueden añadirse:

```bash
ollama pull nomic-embed-text
ollama pull bge-m3
```

3. **Google Gemini API (opcional, disponible en Venezuela):** configurar `GEMINI_API_KEY`
   y `LLM_PROVIDER=gemini` en `.env` (por defecto `GEMINI_MODEL=gemini-3.5-flash-lite`).
4. **Docling (opcional):** si se desea utilizar el extractor opcional (`EXTRACTOR_ENGINE=docling`
   o `auto`), instalar `docling` en el entorno Python. Por defecto el sistema usa
   `EXTRACTOR_ENGINE=nativo` (`pypdf`, `python-docx`, `openpyxl`, `xlrd`).
5. **Corpus documental piloto congelado (IPM):** por defecto `mvp_sig/settings.py`
   apunta a `corpus_piloto_30/` de **Industrias Poliméricas Miranda, C.A. (IPM)** (`30`
   archivos: `16 PDF`, `9 DOCX`, `5 XLSX`; `20 CUMPLE`, `6 CUMPLE_PARCIAL`, `4 NO_CUMPLE`,
   con `10` brechas documentales sembradas). Se puede sobrescribir con `CORPUS_EVIDENCIAS`.

### Instalación

```bash
cd mvp-sig
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # opcional: ajusta modelo, corpus o claves API
```

---

## 4. Uso

### 4.1 Línea de comandos

```bash
python run.py estado                      # estado del sistema (colecciones, modelos)
python run.py ingesta                     # procesa e indexa los 30 documentos de IPM (~75 s)
python run.py ingesta --limite 10         # prueba rápida con 10 documentos
python run.py evidencia --listar          # inventario completo (corpus + manual)
python run.py evidencia --listar --origen corpus   # solo el corpus
python run.py evidencia --nombre "Acta de revisión" --texto "..." --ambitos calidad
python run.py evidencia --archivo "C:\ruta\informe.pdf" --ambitos ambiente
python run.py evidencia --documento 000e4a2e8f2e --ambitos calidad --codigo DOC-DIR-01
python run.py evidencia --reindexar 000e4a2e8f2e   # relee el archivo y conserva los metadatos
python run.py evidencia --excluir 000e4a2e8f2e --motivo "revisión pendiente"
python run.py evidencia --reincorporar 000e4a2e8f2e
python run.py evidencia --eliminar "Acta de revisión.txt"
python run.py diagnostico --limite 5      # diagnostica 5 requisitos
python run.py diagnostico --normas ISO9001 --top-k 5 --proveedor gemini
python run.py matriz                      # solo la matriz de trazabilidad
python run.py kpis                        # matriz de 29 KPIs curados + derivados 9.1
python run.py metricas                    # P@k, R@k, MRR, nDCG sobre los 20 casos IPM
python scripts/medir_coherencia.py        # coherencia cláusula-texto de las 3 normas
python run.py benchmark --modelos ollama/llama3.1:8b gemini/gemini-3.5-flash-lite --limite 5
python run.py n8n                         # estado del orquestador y del flujo exportable
python run.py diagnostico --notificar-n8n # publica el informe en el webhook de n8n
python run.py api                         # API en http://127.0.0.1:8000/docs
python run.py ui                          # interfaz en http://127.0.0.1:8501
```

### 4.2 API REST

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Comprobación de vida |
| GET | `/estado` | Estado de la base vectorial y del LLM |
| GET | `/proveedores` | Inventario de motores y su disponibilidad real |
| GET | `/normas` | Catálogo de normas soportadas |
| GET | `/docs-json` | Listado de rutas registradas |
| GET | `/catalogo` | Catálogo documental ingerido |
| GET | `/requisitos` | Requisitos indexados (filtro por norma/ámbito) |
| POST | `/ingesta` | Procesa e indexa un corpus |
| GET | `/evidencias` | Inventario completo: corpus + manual + excluidas (`origen`, `q`, `incluir_excluidas`) |
| GET | `/evidencias/manuales` | Solo la evidencia registrada a mano |
| POST | `/evidencias` | Registra evidencia a partir de un texto pegado |
| POST | `/evidencias/archivo` | Registra evidencia a partir de un archivo (multipart) |
| PUT | `/evidencias/{documento}` | Corrige la clasificación de un documento y lo reindexa |
| POST | `/evidencias/{documento}/reindexar` | Relee el archivo origen conservando los metadatos |
| POST | `/evidencias/{documento}/excluir` | Retira el documento del diagnóstico sin borrar el archivo |
| POST | `/evidencias/{documento}/reincorporar` | Devuelve al diagnóstico un documento excluido |
| DELETE | `/evidencias/{documento}` | Da de baja una evidencia manual (borra el archivo) |
| POST | `/diagnostico` | Ejecuta el diagnóstico |
| GET | `/diagnostico/ultimo` | Último diagnóstico en memoria |
| GET | `/diagnostico/matriz.csv` | Matriz de trazabilidad en CSV |
| GET | `/diagnostico/informe.html` | Informe HTML autocontenido |
| GET | `/diagnostico/informe.json` | Informe en JSON |
| GET | `/kpis` | Matriz de indicadores + análisis de consistencia |
| GET | `/metricas/recuperacion` | Métricas de recuperación sobre el conjunto de referencia (`?k=5`) |
| GET | `/metricas/diagnostico` | Métricas del último diagnóstico |
| POST | `/benchmark` | Comparación de modelos de lenguaje |

Documentación interactiva: `http://127.0.0.1:8000/docs`.

### 4.3 Interfaz web (`Streamlit`)

`python run.py ui` levanta seis pestañas: **Diagnóstico**, **Matriz de trazabilidad**,
**KPI**, **Evaluación**, **Evidencia** e **Ingesta**.

### 4.4 Registro y edición de la evidencia

En una auditoría real puede llegar evidencia fuera del expediente congelado (un acta nueva,
un correo o un registro actualizado). El sistema demostrativo permite incorporarla
**sin rehacer la ingesta completa**:

1. **La evidencia manual se materializa como archivo** en `data/evidencias_manuales/` para
   que pueda citarse, reindexarse y mostrar su origen. El texto pegado se guarda como
   `.txt` y los archivos subidos se copian conservando su extensión.
2. **El indexado es incremental:** añade los fragmentos al índice existente sin recrear
   toda la colección `evidencias`.
3. **Metadatos explícitos o inferidos:** en la interfaz se eligen el ámbito
   (`calidad`, `ambiente`, `seguridad`, `integral`), el tipo documental, la organización y
   el código; si faltan, se infieren del nombre y del texto.

Si el nombre coincide con un documento del corpus, la copia manual se registra como
`"nombre (manual)"` para distinguirla en la matriz de trazabilidad; si coincide con otra
evidencia manual, actualiza su contenido de forma idempotente. Al volver a correr una
ingesta completa, `Pipeline.ingerir` reindexa automáticamente las evidencias manuales.

### 4.5 Edición del corpus sin rehacer la ingesta

Desde la pestaña **Evidencia** o mediante la CLI (`python run.py evidencia ...`) pueden
ejecutarse cuatro operaciones sobre un documento específico identificado por su `id` (12
hexadecimales derivados de la ruta, `R-04`), su `clave` (`nombre#resumen`) o su nombre
único:

| Operación | Qué hace | Qué conserva |
|---|---|---|
| **Corregir la clasificación** | Cambia ámbito(s), tipo documental, organización y código | Los campos no indicados mantienen su valor |
| **Reindexar** | Vuelve a leer el archivo origen | Los metadatos ya corregidos |
| **Excluir del diagnóstico** | Retira los fragmentos del índice y el documento del catálogo | El archivo original y una copia congelada de sus metadatos en `exclusiones.json` |
| **Reincorporar** | Reindexa el documento desde su archivo | La clasificación que el auditor había corregido |

Si existen documentos homónimos, el sistema rechaza la operación por nombre ambiguo y
solicita el `id` exacto para evitar errores.

---

## 5. Control metodológico: verificación de trazabilidad (`R-01`)

El riesgo clásico de un sistema RAG es que el modelo afirme una cita que no existe
(alucinación) o que resuma la evidencia sin sustento verificable. El motor de diagnóstico
cierra el circuito en tres pasos:

1. El LLM responde con un JSON estructurado (`prompts.py`) que **debe** incluir, por cada
   evidencia citada, la referencia (`E1`, `E2`...) y la **cita literal**.
2. El motor recupera el fragmento asociado a esa referencia y comprueba que la cita
   aparece realmente en él (`contiene_frase`, con normalización de acentos y comparación por
   ventanas para tolerar truncamientos).
3. Si ninguna cita se verifica, el veredicto de cumplimiento **se degrada**:

   | Cita verificable | Resultado |
   |---|---|
   | Al menos una verificada | Se sostiene el veredicto del modelo |
   | Ninguna verificada | `CUMPLE` -> `CUMPLE_PARCIAL`, confianza <= 0,40 |
   | `CUMPLE` sin ninguna cita | -> `NO_CUMPLE`, confianza <= 0,40 |

Este control está cubierto por pruebas unitarias en `tests/test_engine.py`.

---

## 6. Atribución de cláusulas y exigibilidad normativa (`R-02`)

### 6.1 Segmentación y métrica de coherencia

El sistema reconstruye la estructura de cláusulas directamente sobre el texto continuo de
cada norma (`segmentar_por_clausula`) respetando la jerarquía ISO, rechazando referencias
cruzadas (`"véase"`, `"según"`, `"en"`) y conservando página y posición. Para validar esta
atribución sin lógica circular, `mvp_sig/knowledge/coherencia.py` ejecuta seis
comprobaciones independientes (`A` re-anclaje, `B` inicio por encabezado, `C` numeración,
`D` cobertura, `E` identificadores únicos y `F` conformidad con el índice extraído de los
PDF oficiales en `data/seed/arbol_oficial.json`):

```text
ÍNDICE GLOBAL DE COHERENCIA      874/874 comprobaciones superadas -> 100,0 %
  ISO9001    106 encabezados    A 67/67   B 106/106   D 79/79   F 76/76
  ISO14001    99 encabezados    A 38/38   B  99/99   D 71/71   F 52/52
  ISO45001   106 encabezados    A 49/49   B 106/106   D 78/78   F 53/53
  C · huecos de numeración: 1 (informativo) -> ISO9001 faltan 0.1, 0.2, 0.3
```

### 6.2 Filtrado por modalidad exigible

Solo las unidades normativas de las cláusulas `4` a `10` que contienen obligación
explícita (*debe*) ingresan a `iso_requisitos`. Las notas, ejemplos, bibliografía y
recomendaciones (*debería*), junto con la Introducción (cláusula `0`), quedan excluidas
del diagnóstico como unidades informativas (`R-02`).

---

## 7. Resultados verificados en Fase 3.4 (corpus piloto IPM)

Las mediciones reportadas en esta sección corresponden a las ejecuciones reales realizadas
al cierre de la **Fase 3.4** sobre el corpus piloto congelado `corpus_piloto_30/` de
**Industrias Poliméricas Miranda, C.A. (IPM)**. Conforme a la frontera del anteproyecto,
las evaluaciones comparativas formales (`P@5`, `R@5`, `MRR`, `nDCG@5`, comparación
`ChromaDB` vs. `Qdrant`, comparación de modelos de *embeddings* y *benchmarking* sobre
las `10` brechas sembradas) quedan reservadas para la **Fase 4**.

### 7.1 Ingesta `30/30` e integridad documental (`3.4.a`)

| Métrica | Valor verificado |
|---|---|
| Corpus ingerido | `corpus_piloto_30/` (IPM: `16 PDF`, `9 DOCX`, `5 XLSX`) |
| Documentos leídos con éxito | `30 / 30` (`0` fallos) |
| Coincidencia contra `Tabla E3` | `30 / 30` SHA-256 exactos (`12` hex) y `30 / 30` `tipo_documento` exactos |
| Fragmentos indexados (`evidencias`) | `471` |
| Duración de ingesta (`nativo` + `mxbai-embed-large`) | `75,0 s` |
| Comprobación funcional de `Docling` opcional (`DOC-DIR-02.pdf`) | `DOCLING_OK: True`, `2` páginas, `11` bloques, `0` errores |

### 7.2 Matriz de indicadores (`29` KPIs curados)

`python run.py kpis` construye la matriz consolidada de **29 indicadores curados**
aprobados en la Fase 3.2 (`25` operacionales y estratégicos procedentes de
`DOC-DIR-03.xlsx`: `9` Calidad, `8` Ambiente, `8` Seguridad y Salud en el Trabajo; más `4`
transversales de gobernanza `SIG-G01` a `SIG-G04`) junto con los indicadores normativos
derivados de las cláusulas `9.1`. Todos los indicadores de seguridad laboral quedan
asociados a la cláusula `9.1.1` y utilizan el factor base `1.000.000` horas-hombre.

### 7.3 Pruebas puntuales de humo (*smoke tests*, `3.4.b`)

Ejecutadas sobre `ISO9001-5.2.1` e `ISO45001-8.1.1` del corpus IPM (`top-k = 5`,
`temperature = 0,0`):

| Motor evaluado | Resultados obtenidos | Trazabilidad verificada | Latencia media | Tokens (ent. / sal.) | Coste estimado de la prueba |
|---|---|---|---|---|---|
| `ollama/llama3.1:8b` (local) | `2/2 CUMPLE` | `100,0 %` (`1/2` citas en 5.2.1; `3/3` en 8.1.1) | `53,3 s` | `4.306 / 730` | `0,00 USD` (local) |
| `gemini/gemini-3.5-flash-lite` (nube Google) | `ISO9001-5.2.1`: `CUMPLE_PARCIAL` (conf. `0,85`, `2/2` citas en `DOC-DIR-01.docx`); `ISO45001-8.1.1`: `NO_CUMPLE` (conf. `0,95`, activa ruta `R-03`) | `50,0 %` (sobre veredictos aplicables) | `1,98 s` (`3,953 s` total) | `4.119 / 851` | `0,003363 USD` tarifa de lista (`0 USD` nivel gratuito) |

> **Nota sobre modelos Google Gemini:** al probar la API desde Venezuela en diciembre de
> 2026, `gemini-2.5-flash-lite` y `gemini-2.5-flash` devolvieron HTTP 404 por retiro para
> cuentas nuevas por parte de Google, sugiriendo `gemini-3.5-flash-lite`. Con aprobación
> del usuario, `gemini-3.5-flash-lite` quedó configurado como modelo operativo por defecto
> en `mvp_sig/settings.py` y `.env.example`, conservando las entradas de la serie `2.5` en
> `costos.py` como referencia histórica de Fase 3.3.

### 7.4 Catálogo de modelos de referencia y disponibilidad regional (`costos.py`)

| Modelo (Vía) | Familia | Tarifa ref. USD / 1M (ent. / sal.) | Disponibilidad en Venezuela |
|---|---|---|---|
| `Llama 3.1 8B` (`ollama`) | Abierta | `0,00 / 0,00` | Disponible en local (`0 USD` API) |
| `Llama 3.2` (`ollama`) | Abierta | `0,00 / 0,00` | Disponible en local (`0 USD` API) |
| `GPT-OSS 120B` (`ollama` nube) | Abierta MoE | `0,00 / 0,00` | Sujeto a disponibilidad de Ollama Cloud |
| `DeepSeek-V3` (`ollama`) | Abierta | `0,27 / 1,10` | Referencia teórica (GPU dedicada / API paga) |
| `Mistral Large 2` (`ollama`) | Abierta | `2,00 / 6,00` | Referencia teórica (GPU dedicada / API paga) |
| `Gemini 3.5 Flash-Lite` (`gemini`) | Comercial | `0,30 / 2,50` | **Disponible** (reemplazo operativo en Google AI Studio; nivel gratuito) |
| `Gemini 2.5 Flash-Lite` (`gemini`) | Comercial | `0,10 / 0,40` | Retirado para cuentas nuevas (referencia Fase 3.3) |
| `Gemini 2.5 Flash` (`gemini`) | Comercial | `0,30 / 2,50` | Retirado para cuentas nuevas (referencia Fase 3.3) |
| `GPT-4o mini` (`openai`) | Comercial | `0,15 / 0,60` | Referencia teórica (restricción regional VE) |
| `GPT-4o` (`openai`) | Comercial | `2,50 / 10,00` | Referencia teórica (restricción regional VE) |
| `Claude 3.5 Sonnet` (`anthropic`) | Comercial | `3,00 / 15,00` | Referencia teórica (restricción regional VE) |
| `Claude 3 Opus` (`anthropic`) | Comercial | `15,00 / 75,00` | Referencia teórica (restricción regional VE) |

---

## 8. Limitaciones conocidas

1. **La Introducción de ISO 9001 está incompleta en la semilla:** solo incluye `0.4`; faltan
   `0.1`, `0.2`, `0.3` y `0.5`. No afecta al diagnóstico (`R-02` excluye la cláusula `0`),
   pero aparece como hueco informativo en la comprobación `C`.
2. **Alcance de la verificación normativa:** la comprobación `F` valida el índice oficial
   de cláusulas y sus títulos al `100,0 %`, sin sustituir un cotejo frase a frase del
   cuerpo completo de cada PDF oficial.
3. **Dependencia del idioma en *embeddings* base:** `mxbai-embed-large` está orientado al
   inglés frente a un corpus procedimental en español; la comparación cuantitativa contra
   `nomic-embed-text` y `bge-m3` se ejecutará en la Fase 4 mediante
   `scripts/experimento_embeddings.py`.
4. **Exclusión anclada a ruta absoluta y edición sin historial:** las exclusiones en
   `data/catalog/exclusiones.json` dependen de la ruta del archivo en disco, y corregir
   metadatos sobrescribe el campo anterior en `catalogo_evidencias.json`.
5. **Restricción geográfica de proveedores cerrados:** OpenAI y Anthropic presentan
   bloqueos regionales desde Venezuela y se conservan en el catálogo únicamente como
   referencia económica o para ejecución externa fuera de restricción.

---

## 9. Pruebas

```bash
python -m pytest
```

**363 pruebas unitarias** (`0` fallos, `~42 s` de ejecución) que **no requieren Ollama ni
conexión a red**: emplean `HashEmbeddings` determinista y un proveedor simulado (`LLMFalso`)
aislados en `tmp_path` (`tests/conftest.py`). Cubren pre-procesamiento, limpieza de tablas
ruidosas, extractores (incluido `Docling` simulado y real opcional), atribución de
cláusulas y conformidad con el árbol oficial, verificación de citas (`R-01`), catálogo de
`29 KPIs`, `20` casos de referencia IPM (`goldset.py`), proveedor `GeminiProvider`, tarifas
de los `12` modelos y disponibilidad regional en Venezuela, resiliencia HTTP (`429`/`Retry-After`, `503` y fallo inmediato en `404`), flujo `n8n`, API REST, interfaz (`width="stretch"`) y aislamiento del catálogo productivo.

---

## 10. Configuración

Todas las opciones se ajustan mediante variables de entorno o archivo `.env` (ver
`.env.example`):

| Variable | Por defecto | Descripción |
|---|---|---|
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Servidor de Ollama (usar literal IPv4 en Windows) |
| `EMBEDDING_MODEL` | `mxbai-embed-large` | Modelo de embeddings (`mxbai-embed-large`, `nomic-embed-text`, `bge-m3`) |
| `EMBEDDING_DIM` | `1024` | Dimensión del vector (`1024` o `768`) |
| `CHAT_MODEL` | `llama3.1:8b` | Modelo de chat local en Ollama |
| `LLM_PROVIDER` | `ollama` | `ollama`, `gemini`, `openai`, `anthropic`, `openrouter` |
| `GEMINI_API_KEY` | *(vacío)* | Clave de Google Gemini API (Google AI Studio) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Modelo comercial activo de Google Gemini |
| `LLM_TEMPERATURE` | `0.0` | Temperatura de muestreo |
| `LLM_MAX_TOKENS` | `1200` | Límite de tokens de salida |
| `CORPUS_EVIDENCIAS` | `corpus_piloto_30/` (IPM) | Carpeta del corpus documental a indexar |
| `EXTRACTOR_ENGINE` | `nativo` | `nativo` (`pypdf`/`python-docx`/`openpyxl`/`xlrd`), `auto` o `docling` |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `1200` / `200` | Segmentación de la evidencia |
| `HEADER_FOOTER_RATIO` | `0.35` | Umbral de frecuencia para depurar encabezados/pies repetidos |
| `TOP_K` | `5` | Fragmentos recuperados por requisito |
| `SCORE_MIN` | `0.15` | Umbral mínimo de similitud coseno |
| `CONTEXT_CHARS` | `6000` | Presupuesto de contexto enviado al LLM |
| `HTTP_RETRIES` | `3` | Reintentos HTTP ante fallos transitorios (`RNF-02`) |
| `N8N_WEBHOOK` | *(vacío)* | Webhook del orquestador `n8n` al que se publica el informe |

---

## 11. Relación con las fases del anteproyecto

| Fase del anteproyecto | Componente del sistema demostrativo |
|---|---|
| 3.1 Metodología documental y corpus | `corpus_piloto_30/` (30 docs IPM) + `ingestion/catalog.py` (`R-04`, SHA-256) |
| 3.2 Indicadores por ámbito | `diagnosis/kpis.py` (29 KPIs curados + derivados de `9.1`) |
| 3.3 Diseño arquitectónico | `knowledge/` (`ChromaDB`, embeddings, requisitos) + `costos.py` (catálogo y Venezuela) |
| 3.4.a Módulo de pre-procesamiento | `ingestion/` (`extractors.py` nativo + `Docling` opcional, `cleaner.py` con limpieza de tablas, `manual.py`) + `knowledge/requirements.py` + `knowledge/arbol_oficial.py` |
| 3.4.b Automatización del flujo y *prompt* | `diagnosis/prompts.py` + `diagnosis/engine.py` (`R-01`) + `llm/provider.py` (`Ollama` y `GeminiProvider`) + `integrations/n8n.py` + `workflows/diagnostico_sig_n8n.json` (`R-03`) |
| 4.1 / 4.2 Evaluación (siguiente fase) | `evaluation/` (`goldset.py` IPM, `metrics.py`, `benchmark.py`) + `scripts/experimento_*.py` + `knowledge/coherencia.py` |
| 5. Documentación y trazabilidad | `diagnosis/traceability.py` (CSV/JSON/HTML) + API REST + UI Streamlit |
