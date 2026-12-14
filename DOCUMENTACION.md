# Documentación de operación · Sistema demostrativo de diagnóstico inteligente de SIG

Guía completa para **instalar, ejecutar y verificar** el sistema demostrativo de
diagnóstico de Sistemas Integrados de Gestión (ISO 9001:2015 / ISO 14001:2015 /
ISO 45001:2018) basado en IA generativa y arquitectura RAG.

- **Estado verificado:** 363 pruebas unitarias · 363 pasan en ~42 s · corpus piloto congelado IPM de 30 documentos.
- **Entorno de referencia:** Windows 11 · Python 3.13.14 · Ollama + Google Gemini API (`gemini-3.5-flash-lite`).
- **Documento complementario:** `README.md` (arquitectura, resultados verificados en Fase 3.4 y limitaciones).

> Los comandos de esta guía se escriben para **Windows / PowerShell**. En Linux o macOS
> las equivalencias son `source .venv/bin/activate` y `export VAR=valor`.

---

## Índice

1. [Qué hace el proyecto](#1-qué-hace-el-proyecto)
2. [Requisitos previos](#2-requisitos-previos)
3. [Instalación](#3-instalación)
4. [Configuración](#4-configuración)
5. [Estructura de datos generada](#5-estructura-de-datos-generada)
6. [Ejecución: flujo completo](#6-ejecución-flujo-completo)
7. [Cómo ejecutar las pruebas](#7-cómo-ejecutar-las-pruebas)
8. [API REST](#8-api-rest)
9. [Interfaz web](#9-interfaz-web)
10. [Solución de problemas](#10-solución-de-problemas)
11. [Checklist de reproducibilidad](#11-checklist-de-reproducibilidad)

---

## 1. Qué hace el proyecto

El sistema recorre seis fases encadenadas y deja traza de cada una en
`Runtime.pasos_completados`:

```text
ingesta -> indexación -> recuperación -> generación -> verificación -> informe
```

| Fase | Qué ocurre | Artefacto |
|---|---|---|
| **Ingesta** | Extrae texto de PDF/DOCX/XLSX/XLS (nativo o `Docling` opcional), limpia tablas ruidosas y segmenta | 471 fragmentos del corpus IPM en ChromaDB |
| **Indexación** | Reconstruye las unidades exigibles de las 3 normas (`R-02`) | Colección `iso_requisitos` |
| **Recuperación** | Búsqueda semántica por requisito normativo | Top-`k` fragmentos con metadatos |
| **Generación** | El LLM (`Ollama`, `Gemini` u otro proveedor) emite veredicto + citas textuales | JSON validado |
| **Verificación** | Cada cita se re-verifica contra el fragmento recuperado (`R-01`) | Veredicto degradado si no se sostiene |
| **Informe** | Matriz de trazabilidad, 29 KPIs y métricas | CSV · JSON · HTML · MD |

El **aporte central** es la verificación de trazabilidad (`R-01`): si el modelo afirma una
cita que no existe en el fragmento recuperado, el veredicto de cumplimiento se degrada
(`CUMPLE` -> `CUMPLE_PARCIAL` -> `NO_CUMPLE`). Es lo que separa este sistema demostrativo
de una simple consulta a un LLM.

---

## 2. Requisitos previos

### 2.1 Software

| Componente | Versión verificada | Obligatorio |
|---|---|---|
| Python | 3.13.14 (mínimo 3.10) | Sí |
| Ollama | Servidor local activo (`127.0.0.1:11434`) | Sí (para embeddings locales y modelos locales) |
| Docling | 2.124.0 | Opcional (`EXTRACTOR_ENGINE=docling` o `auto`) |
| Git | Cualquiera | No |

### 2.2 Modelos (descargados desde Ollama)

```powershell
ollama pull llama3.1:8b        # modelo de chat local de referencia
ollama pull mxbai-embed-large  # embeddings base (1.024 dimensiones)
```

Modelos adicionales preparados en la configuración para pruebas de Fase 4:

```powershell
ollama pull nomic-embed-text   # embeddings multilingüe ligero (768 dimensiones)
ollama pull bge-m3             # embeddings multilingüe de contexto largo (1.024 dimensiones)
```

### 2.3 Hardware

| Recurso | Mínimo | Recomendado | Nota |
|---|---|---|---|
| RAM | 8 GB | 16 GB | Con `llama3.1:8b` local la memoria se comparte con embeddings |
| Disco | 2 GB | 5 GB | Corpus + ChromaDB + informes |
| GPU | No requerida | Cualquiera | El modelo local corre en CPU o mediante API con Google Gemini |

### 2.4 Corpus piloto de evidencias (IPM)

Por defecto el sistema resuelve el corpus piloto congelado de **Industrias Poliméricas
Miranda, C.A. (IPM)** ubicado en `C:\Users\josey\OneDrive\Desktop\agente tesis\creaciones de antigravity\corpus_piloto_30`
(`30` archivos técnicos: `16 PDF`, `9 DOCX`, `5 XLSX`; `20 CUMPLE`, `6 CUMPLE_PARCIAL`,
`4 NO_CUMPLE`, con `10` brechas documentales sembradas).

La ruta se resuelve en este orden (`mvp_sig/settings.py::resolver_corpus`):

1. Variable de entorno `CORPUS_EVIDENCIAS`.
2. Ruta por defecto hacia `corpus_piloto_30`.
3. Ruta alternativa relativa bajo el espacio de trabajo.

> Para evaluar otro expediente basta con definir `CORPUS_EVIDENCIAS` en `.env` o pasar
> `--ruta` al comando `ingesta`.

### 2.5 Semilla normativa

Los tres JSON de `data/seed/iso_fragments/` (`ISO 45001_2018_fragmentos.json`,
`UNE-EN ISO 14001_2015_fragmentos.json`, `UNE-EN ISO 9001 2015_fragmentos.json`) son el
material de entrada del corpus normativo y ya vienen incluidos en el repositorio.

---

## 3. Instalación

### 3.1 Opción A: entorno virtual (recomendado)

```powershell
cd "C:\Users\josey\OneDrive\Desktop\Tesis\programacion\mvp-sig"

python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3.2 Opción B: Python del sistema

```powershell
cd "C:\Users\josey\OneDrive\Desktop\Tesis\programacion\mvp-sig"
python -m pip install -r requirements.txt
```

Versiones efectivamente verificadas en esta máquina:

```text
pytest==9.1.1          chromadb==1.5.9      fastapi==0.139.0     uvicorn==0.47.0
streamlit==1.66.0      ollama==0.6.1        requests==2.32.5     pydantic>=2.7
pypdf==6.9.2           python-docx==1.2.0   openpyxl==3.1.5      xlrd==2.0.2
olefile==0.47          numpy==2.4.2         pandas==2.3.3        docling==2.124.0 (opcional)
```

### 3.3 Verificación de la instalación

```powershell
python -c "import chromadb, fastapi, streamlit, docx, openpyxl, xlrd, pypdf; print('dependencias OK')"
python -m pytest --collect-only -q | Select-Object -Last 3   # debe listar 363 pruebas
```

### 3.4 Arrancar Ollama

```powershell
ollama serve            # deja el servidor escuchando en 127.0.0.1:11434
```

En Windows, la aplicación de escritorio de Ollama ya levanta el servicio. Comprobación:

```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags | ConvertTo-Json -Depth 3
```

Debe listar `llama3.1:8b` y `mxbai-embed-large`.

---

## 4. Configuración

Todo se controla por variables de entorno. Copiar `.env.example` a `.env` y ajustar lo
necesario; **todos los valores tienen un valor por defecto funcional**.

```powershell
copy .env.example .env
```

### 4.1 Variables principales

| Variable | Por defecto | Efecto |
|---|---|---|
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Servidor de Ollama. **Usar el literal IPv4** (ver §10.1) |
| `EMBEDDING_MODEL` | `mxbai-embed-large` | Modelo de embeddings (`mxbai-embed-large`, `nomic-embed-text`, `bge-m3`) |
| `EMBEDDING_DIM` | `1024` | Debe coincidir con la dimensión real del modelo (`1024` o `768`) |
| `CHAT_MODEL` | `llama3.1:8b` | Modelo de chat local en Ollama |
| `LLM_PROVIDER` | `ollama` | `ollama`, `gemini`, `openai`, `anthropic`, `openrouter` |
| `GEMINI_API_KEY` | *(vacío)* | Clave de Google Gemini API (Google AI Studio) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Modelo comercial activo de Google Gemini |
| `LLM_TEMPERATURE` | `0.0` | Temperatura `0,0` para respuestas reproducibles |
| `LLM_MAX_TOKENS` | `1200` | Tope de tokens de salida por respuesta |
| `CORPUS_EVIDENCIAS` | `corpus_piloto_30` (IPM) | Carpeta de documentación a indexar |
| `EXTRACTOR_ENGINE` | `nativo` | `nativo` (`pypdf`/`python-docx`/`openpyxl`/`xlrd`), `auto` o `docling` |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `1200` / `200` | Segmentación de la evidencia |
| `HEADER_FOOTER_RATIO` | `0.35` | Umbral para depurar encabezados y pies repetitivos |
| `TOP_K` | `5` | Fragmentos recuperados por requisito |
| `SCORE_MIN` | `0.15` | Umbral mínimo de similitud coseno |
| `CONTEXT_CHARS` | `6000` | Presupuesto de contexto enviado al LLM |
| `OLLAMA_CONNECT_TIMEOUT` | `10` | Segundos de espera al conectar |
| `HTTP_RETRIES` | `3` | Reintentos ante fallos de red transitorios (`RNF-02`) |
| `N8N_WEBHOOK` | *(vacío)* | Webhook opcional del orquestador `n8n` |

### 4.2 Proveedores en la nube (intercambiables, `RNF-03`)

Para usar **Google Gemini API** (disponible en Venezuela con nivel gratuito oficial en
Google AI Studio) basta configurar en `.env`:

```ini
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza...
GEMINI_MODEL=gemini-3.5-flash-lite
```

También están soportados `openai` (`OPENAI_API_KEY`, `OPENAI_MODEL`), `anthropic`
(`ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`) y `openrouter` (`OPENROUTER_API_KEY`,
`OPENROUTER_MODEL`) para entornos donde no apliquen restricciones regionales.

> Los **embeddings** siguen siendo locales con `Ollama` (`mxbai-embed-large`) en todos los
> casos: solo el modelo de razonamiento y generación es intercambiable.

### 4.3 Comprobar la configuración efectiva

```powershell
python run.py estado
```

Debe mostrar el estado de las colecciones en `ChromaDB` (`iso_requisitos` indexados y
`471` fragmentos de `evidencias` tras ingerir IPM) junto con el proveedor activo (`ollama` o
`gemini`) y su modelo configurado.

---

## 5. Estructura de datos generada

`data/` es la única carpeta que el sistema escribe durante su operación.

```text
data/
├── seed/iso_fragments/          # (entradas) JSON de las 3 normas; no se regenera
│   ├── ISO 45001_2018_fragmentos.json
│   ├── UNE-EN ISO 14001_2015_fragmentos.json
│   └── UNE-EN ISO 9001 2015_fragmentos.json
├── seed/arbol_oficial.json      # árbol canónico de cláusulas extraído de los PDF oficiales
├── storage/
│   ├── chroma/                  # base vectorial persistente (2 colecciones)
│   │   ├── iso_requisitos/      #   unidades exigibles de las 3 normas (R-02)
│   │   └── evidencias/          #   471 fragmentos del corpus IPM
│   └── cache/
├── catalog/
│   ├── catalogo_evidencias.json # inventario del corpus ingerido (30 registros IPM)
│   └── exclusiones.json         # documentos retirados del diagnóstico (persistente)
├── evidencias_manuales/         # evidencia registrada a mano (auditable en disco)
└── reports/                     # informes exportados
    ├── diagnostico_<timestamp>.{csv,json,html}
    ├── matriz_kpis.{csv,json}
    ├── benchmark.{csv,md,json}
    ├── costo_efectividad.md
    ├── experimento_bd_vectorial.json
    └── experimento_embeddings.json
```

### 5.1 Cómo se borra y se regenera

```powershell
# Reinicio total de la base vectorial (se reconstruye con `ingesta`)
Remove-Item -Recurse -Force data\storage\chroma
Remove-Item -Force data\catalog\catalogo_evidencias.json
Remove-Item -Force data\catalog\exclusiones.json   # opcional: revocar exclusiones
python run.py ingesta
```

> `exclusiones.json` **no** se borra al reindexar: hace que una ingesta completa respete
> los documentos que el auditor retiró del alcance diagnóstico.

### 5.2 Catálogo documental

`data/catalog/catalogo_evidencias.json` registra cada documento con su ruta, huella
`sha256` (12 hexadecimales, regla `R-04`), tipo documental, ámbitos y número de
fragmentos. Cada registro incluye `id` y `clave` (`nombre#resumen`) para distinguir con
precisión documentos incluso si existen nombres homónimos.

```powershell
python -c "import json;from pathlib import Path;c=json.loads(Path('data/catalog/catalogo_evidencias.json').read_text(encoding='utf-8'));print(c['documentos_ok'],'ok /',c['documentos_fallidos'],'fallidos')"
```

### 5.2b Exclusiones persistentes

`data/catalog/exclusiones.json` conserva la `clave`, el `id`, la ruta, el motivo, la fecha
y una **copia congelada de los metadatos** que tenía el documento al excluirlo, de modo que
al reincorporarlo recupera su clasificación. `Pipeline.ingerir` omite las rutas excluidas
sin borrar el archivo original en disco.

### 5.3 Árbol canónico de cláusulas

`data/seed/arbol_oficial.json` contiene el índice de cláusulas y títulos extraído de los
PDF oficiales. Es la referencia de la comprobación **F** de coherencia y puede
regenerarse con `python scripts\generar_arbol_oficial.py`.

### 5.4 Evidencia registrada a mano

`data/evidencias_manuales/` materializa cada evidencia registrada manualmente (`.txt` para
texto pegado o copia del archivo subido). La ingesta es incremental y `Pipeline.ingerir`
la reindexa automáticamente al terminar una corrida completa.

---

## 6. Ejecución: flujo completo

Orden recomendado para una corrida limpia. Los pasos 1 a 3b no necesitan el LLM; del paso 4
en adelante sí.

### Paso 0: Verificar Ollama

```powershell
ollama list
```

### Paso 1: Ingesta del corpus piloto IPM

```powershell
python run.py ingesta
```

- Extrae (nativo por defecto o `Docling` si se configura `EXTRACTOR_ENGINE`), limpia texto
  y tablas ruidosas, segmenta y vectoriza los `30` documentos de IPM.
- Recrea las colecciones `evidencias` (`471` fragmentos) e `iso_requisitos`.
- Escribe `data/catalog/catalogo_evidencias.json` (`30` ok, `0` fallidos).
- **Duración verificada en Fase 3.4:** `75,0 s` con `motor="nativo"` y `mxbai-embed-large`.

Variantes:

```powershell
python run.py ingesta --limite 10                 # prueba rápida con 10 documentos
python run.py ingesta --ruta "D:\mi\corpus"       # otro corpus
python run.py ingesta --extensiones .pdf .docx     # solo ciertas extensiones
```

> **Importante:** no abra la base vectorial desde otro proceso mientras corre la ingesta.
> La colección queda invalidada y ChromaDB lanza `NotFoundError`. Ver §10.2.

### Paso 2: Comprobar el estado

```powershell
python run.py estado
```

Debe mostrar `471` fragmentos en `evidencias`, `30` documentos en el catálogo IPM y el
proveedor LLM activo.

### Paso 3: Verificar la coherencia de la atribución de cláusulas

```powershell
python scripts\medir_coherencia.py
```

Re-deriva de forma independiente los anclajes de cada requisito sobre el documento
continuo. Referencia verificada: **874/874 -> 100,0 %**, de las cuales **181/181**
corresponden a la comprobación **F** (conformidad con el árbol oficial de las tres normas).

### Paso 3b: Registrar evidencia manual (incremental)

```powershell
# Texto pegado
python run.py evidencia --nombre "Acta de revisión por la dirección 2026-08" `
                        --texto "La dirección de IPM revisó el sistema integrado de gestión..." `
                        --ambitos calidad integral --tipo acta

# Archivo suelto (PDF, DOCX, XLSX, XLS, TXT)
python run.py evidencia --archivo "D:\evidencias\informe-ambiental.pdf" --ambitos ambiente

# Inventario y baja
python run.py evidencia --listar
python run.py evidencia --listar --origen corpus      # solo el corpus
python run.py evidencia --eliminar "Acta de revisión por la dirección 2026-08.txt"
```

### Paso 3c: Corregir la clasificación del corpus

Estas cuatro operaciones son puntuales y actualizan un solo documento sin rehacer toda la
ingesta:

```powershell
# 1) Localizar el documento y su id
python run.py evidencia --listar --origen corpus

# 2) Corregir la clasificación (los campos no indicados se conservan)
python run.py evidencia --documento 000e4a2e8f2e --ambitos calidad --tipo manual `
                        --organizacion "Industrias Poliméricas Miranda, C.A." --codigo "DOC-DIR-01"

# 3) Releer el archivo origen conservando la clasificación
python run.py evidencia --reindexar 000e4a2e8f2e

# 4) Retirar del diagnóstico sin borrar el archivo, y devolverlo después
python run.py evidencia --excluir 000e4a2e8f2e --motivo "en revisión"
python run.py evidencia --reincorporar 000e4a2e8f2e
```

Todas las operaciones aceptan el `id`, la `clave` (`nombre#resumen`) o el nombre único del
documento. Si existen homónimos, el sistema rechaza el nombre ambiguo y lista los `id`
candidatos.

### Paso 4: Diagnóstico de cumplimiento

```powershell
python run.py diagnostico --limite 5 --organizacion "Industrias Poliméricas Miranda, C.A. (IPM)"
```

Ejecuta requisito por requisito: recuperación -> *prompt* -> LLM -> verificación de citas
(`R-01`). Imprime el veredicto por requisito, la tasa de cumplimiento, la trazabilidad
verificada y la latencia media, y exporta `diagnostico_<timestamp>.{csv,json,html}`.

Opciones adicionales:

```powershell
python run.py diagnostico --normas ISO45001               # solo una norma
python run.py diagnostico --ambitos calidad ambiente        # solo dos ámbitos
python run.py diagnostico --top-k 5                       # fragmentos por requisito
python run.py diagnostico --sin-resumen                   # sin resumen ejecutivo
python run.py diagnostico --proveedor gemini --modelo gemini-3.5-flash-lite
```

Solo la matriz de trazabilidad:

```powershell
python run.py matriz --limite 10
```

### Paso 5: Matriz de indicadores (`29` KPIs curados)

```powershell
python run.py kpis
```

Genera `matriz_kpis.csv` y `matriz_kpis.json` con los **29 KPIs curados** aprobados en la
Fase 3.2 (`25` operacionales y estratégicos de `DOC-DIR-03.xlsx`: `9` Calidad, `8`
Ambiente, `8` SST; más `4` transversales de gobernanza `SIG-G01` a `SIG-G04`) junto con los
indicadores normativos derivados de `9.1` y el análisis de consistencia.

### Paso 6: Métricas de recuperación sobre el conjunto de referencia (Fase 4)

```powershell
python run.py metricas --k 5
```

Evalúa `P@k`, `R@k`, `MRR` y `nDCG` en los niveles de **fragmento** y **documento** sobre
los `20` casos de referencia de IPM definidos en `mvp_sig/evaluation/goldset.py`. Esta
corrida comparativa completa sobre IPM pertenece a la **Fase 4** del cronograma.

### Paso 7: Experimentos comparativos reservados para la Fase 4

1. **Sensibilidad a `k` y recuperación híbrida:**

```powershell
python scripts\experimento_recuperacion.py
python scripts\experimento_recuperacion.py --k 5 10 20 50 100
```

2. **Base de datos vectorial (`ChromaDB` vs. `Qdrant`):**

```powershell
python scripts\experimento_bd_vectorial.py
```

Requiere `qdrant-client` (opcional: `pip install qdrant-client`). Sin él, mide únicamente
`ChromaDB` y lo deja declarado en `data/reports/experimento_bd_vectorial.json`.

3. **Modelos de *embeddings* (`mxbai-embed-large` vs. `nomic-embed-text` vs. `bge-m3`):**

```powershell
python scripts\experimento_embeddings.py
```

Reindexa los fragmentos en una base temporal sin tocar `data/storage/chroma` y escribe
`data/reports/experimento_embeddings.json`. Requiere descargar los modelos candidatos en
Ollama (`ollama pull nomic-embed-text` y `ollama pull bge-m3`).

### Paso 8: Benchmarking de modelos (infraestructura lista para Fase 4)

```powershell
python run.py benchmark --modelos ollama/llama3.1:8b gemini/gemini-3.5-flash-lite --limite 5
```

Compara motores sobre los mismos requisitos en cumplimiento, trazabilidad verificada,
latencia, consumo de tokens y coste estimado. Escribe `benchmark.csv`, `benchmark.md`,
`benchmark.json` y `costo_efectividad.md` (con disponibilidad regional en Venezuela).

Ejemplo incluyendo el catálogo completo de referencia:

```powershell
python run.py benchmark --limite 5 --modelos `
  ollama/llama3.1:8b ollama/llama3.2 ollama/gpt-oss:120b-cloud `
  ollama/deepseek-v3 ollama/mistral-large `
  gemini/gemini-3.5-flash-lite `
  openai/gpt-4o-mini openai/gpt-4o `
  anthropic/claude-3-5-sonnet-latest anthropic/claude-3-opus-20240229
```

Los modelos no ejecutables por hardware, clave o restricción regional en Venezuela se
reportan explícitamente con su motivo y su estimación teórica de coste.

### Paso 8b: Orquestador `n8n` (Fase 3.4.b)

```powershell
python run.py n8n                          # valida el flujo exportable y el webhook
python run.py diagnostico --notificar-n8n  # publica el informe en N8N_WEBHOOK
```

El flujo importable de cinco nodos reside en `workflows/diagnostico_sig_n8n.json` (en
`n8n`: "Workflows -> Import from File"). El flujo recibe una petición por *webhook*,
invoca `POST /diagnostico` y enruta según el veredicto (`R-03`: alerta de no conformidad si
existe algún `NO_CUMPLE`, revisión si existen `CUMPLE_PARCIAL` o consolidación de informe).

### Paso 9: Levantar los servicios

```powershell
python run.py api --puerto 8000     # API en http://127.0.0.1:8000/docs
python run.py ui  --puerto 8501     # interfaz en http://127.0.0.1:8501
```

---

## 7. Cómo ejecutar las pruebas

### 7.1 Características de la suite

| Aspecto | Valor |
|---|---|
| Total de pruebas | **363** |
| Duración | ~42 s |
| Requiere Ollama | **No** |
| Requiere red o API key | **No** |
| Requiere el corpus real | **No** (la verificación de IPM valida si la carpeta existe) |
| Escribe en `data/` | **No**; Chroma, el catálogo y manuales se aíslan en `tmp_path` |

La suite emplea **embeddings deterministas de respaldo** (`HashEmbeddings`) y un
**proveedor de lenguaje simulado** (`LLMFalso`) definidos en `tests/conftest.py`.

### 7.2 Comandos

```powershell
# Suite completa
python -m pytest

# Con detalle de cada prueba
python -m pytest -v

# Solo un archivo
python -m pytest tests\test_requirements.py -v

# Solo una clase o prueba
python -m pytest tests\test_engine.py::TestVerificacionDeCitas::test_cita_inventada_degrada_el_veredicto -v

# Por nombre (subcadena)
python -m pytest -k "gemini"
```

### 7.3 Qué cubre cada archivo (`363` pruebas en total)

| Archivo | Pruebas | Cobertura |
|---|---:|---|
| `tests/test_edicion_corpus.py` | 36 | Edición del corpus: `id`/`clave` frente a homónimos, resolución de referencias, exclusión persistente, reincorporación, corrección de metadatos, reindexado y API REST |
| `tests/test_evidencia_manual.py` | 35 | Registro de evidencia manual: materialización, idempotencia, colisión de nombres, indexación incremental, baja selectiva y API REST |
| `tests/test_requirements.py` | 29 | Detección de cláusulas, casos límite, segmentación, corpus de requisitos y coherencia interna |
| `tests/test_api.py` | 27 | Endpoints básicos, `VectorStore`, esquema de respuesta y diagnóstico end-to-end simulado |
| `tests/test_kpis_y_metricas.py` | 27 | Catálogo curado de 29 KPIs (incl. SST bajo `9.1.1` y base `1.000.000`), `goldset.py` de 20 casos IPM, métricas de recuperación y acuerdo inter-modelo |
| `tests/test_ingestion.py` | 26 | Extractores PDF/DOCX/XLSX/XLS/TXT, `Docling` simulado y opcional, `sniff_mime`, clasificación IPM por prefijos y catálogos |
| `tests/test_text.py` | 26 | Normalización, limpieza de ruido ISO, similitud, `contiene_frase` y división de oraciones |
| `tests/test_arbol_oficial.py` | 24 | Árbol canónico de las tres normas y comprobación `F` de conformidad con los PDF oficiales |
| `tests/test_llm_provider.py` | 24 | Parseo JSON, `GeminiProvider` (filtrado de pensamientos y tokens), Ollama, OpenAI, Anthropic y OpenRouter |
| `tests/test_costos.py` | 20 | Modelo de costes, 12 referencias (`Gemini 3.5 Flash-Lite`, `Claude 3 Opus`, serie 2.5 histórica), disponibilidad regional VE y motivos |
| `tests/test_cleaner.py` | 18 | Limpieza de documentos, eliminación de tablas ruidosas, segmentación y pre-limpieza de citas |
| `tests/test_n8n.py` | 16 | Integración `n8n`, notificación *best-effort*, payload de diagnóstico y validación de los 5 nodos del flujo exportable |
| `tests/test_engine.py` | 14 | Verificación de citas (`R-01`, alucinación -> degradación), robustez del motor y métricas |
| `tests/test_resiliencia.py` | 17 | Normalización de URL, sesión persistente, reintentos (`429`/`Retry-After`, `503` y fallo inmediato `404`), volcado incremental y aislamiento del catálogo |
| `tests/test_traceability.py` | 9 | Filas de la matriz y exportaciones CSV/JSON/HTML |
| `tests/test_benchmark.py` | 7 | Corrida de comparación de modelos y exportaciones |
| `tests/test_ui_y_prompts.py` | 8 | Contrato de los *prompts* del auditor y controles vigentes de Streamlit (`width="stretch"`) |

### 7.4 Pruebas clave del aporte metodológico

```powershell
python -m pytest tests\test_engine.py::TestVerificacionDeCitas -v
python -m pytest tests\test_requirements.py::TestCoherencia -v
python -m pytest tests\test_resiliencia.py::TestAislamientoDelCatalogo -v
```

---

## 8. API REST

```powershell
python run.py api --host 127.0.0.1 --puerto 8000
# o directamente:
python -m uvicorn mvp_sig.api.main:app --host 127.0.0.1 --port 8000
```

Documentación interactiva: `http://127.0.0.1:8000/docs` (Swagger) y `/redoc`.

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Comprobación de vida |
| GET | `/estado` | Estado de la base vectorial y del LLM |
| GET | `/proveedores` | Inventario de motores y su disponibilidad real |
| GET | `/normas` | Catálogo de normas soportadas |
| GET | `/docs-json` | Listado de rutas registradas |
| GET | `/catalogo` | Catálogo documental ingerido |
| GET | `/requisitos` | Requisitos indexados (filtro por `norma` / `ambito`) |
| POST | `/ingesta` | Procesa e indexa un corpus |
| GET | `/evidencias` | Inventario completo (`origen`, `q`, `incluir_excluidas`) |
| GET | `/evidencias/manuales` | Solo evidencia registrada manualmente |
| POST | `/evidencias` | Registra evidencia a partir de texto pegado |
| POST | `/evidencias/archivo` | Registra evidencia a partir de archivo multipart |
| PUT | `/evidencias/{documento}` | Corrige clasificación de un documento y lo reindexa |
| POST | `/evidencias/{documento}/reindexar` | Relee el archivo origen conservando metadatos |
| POST | `/evidencias/{documento}/excluir` | Retira el documento del diagnóstico sin borrar el archivo |
| POST | `/evidencias/{documento}/reincorporar` | Devuelve al diagnóstico un documento excluido |
| DELETE | `/evidencias/{documento}` | Da de baja una evidencia manual (borra el archivo) |
| POST | `/diagnostico` | Ejecuta el diagnóstico |
| GET | `/diagnostico/ultimo` | Último diagnóstico en memoria |
| GET | `/diagnostico/matriz.csv` | Matriz de trazabilidad en CSV |
| GET | `/diagnostico/informe.html` | Informe autocontenido |
| GET | `/diagnostico/informe.json` | Informe en JSON |
| GET | `/kpis` | Matriz de indicadores + análisis de consistencia |
| GET | `/metricas/recuperacion` | Métricas de recuperación sobre el conjunto de referencia (`?k=5`) |
| GET | `/metricas/diagnostico` | Métricas del último diagnóstico |
| POST | `/benchmark` | Comparación de modelos de lenguaje |

### 8.1 Ejemplos de consumo

```powershell
# Estado
Invoke-RestMethod http://127.0.0.1:8000/estado | ConvertTo-Json -Depth 4

# Diagnóstico de 2 requisitos para IPM con Gemini 3.5 Flash-Lite
$body = @{ limite = 2; organizacion = "Industrias Poliméricas Miranda, C.A. (IPM)"; proveedor = "gemini"; modelo = "gemini-3.5-flash-lite"; con_resumen = $false } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/diagnostico -Method Post `
  -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 6

# KPIs
Invoke-RestMethod http://127.0.0.1:8000/kpis | ConvertTo-Json -Depth 4

# Descargar la matriz de trazabilidad
Invoke-WebRequest http://127.0.0.1:8000/diagnostico/matriz.csv -OutFile matriz.csv
```

---

## 9. Interfaz web

```powershell
python run.py ui --puerto 8501
```

O directamente:

```powershell
python -m streamlit run mvp_sig\ui\app.py --server.port 8501
```

Seis pestañas disponibles:

| Pestaña | Contenido |
|---|---|
| **Diagnóstico** | Selección de normas/ámbitos, proveedor/modelo (`ollama`, `gemini`, etc.), ejecución y veredicto por requisito |
| **Matriz de trazabilidad** | Tabla requisito -> evidencia verificada, con exportación CSV/JSON/HTML |
| **KPI** | Matriz de 29 indicadores por ámbito y análisis de consistencia |
| **Evaluación** | Métricas de recuperación sobre los 20 casos IPM y benchmarking de modelos |
| **Evidencia** | Registro manual (texto o archivo) y edición del corpus (corrección de metadatos, reindexado, exclusión y reincorporación) |
| **Ingesta** | Estado del corpus, selección de motor (`nativo` / `auto` / `docling`) y reindexación |

---

## 10. Solución de problemas

### 10.1 La ingesta se detiene sin error aparente

**Causa:** `OLLAMA_URL` configurado con `localhost` o `::1`. En Windows `localhost` resuelve
primero a IPv6 y el intento queda en espera antes de pasar a IPv4.
**Solución:** fijar `OLLAMA_URL=http://127.0.0.1:11434`. `mvp_sig/utils/http.py`
normaliza además cualquier URL con `localhost` y reutiliza sesión *keep-alive*.

### 10.2 `NotFoundError` de ChromaDB durante la ingesta

**Causa:** otro proceso abrió la base vectorial persistente mientras corría la ingesta.
**Solución:** cerrar cualquier proceso que acceda a `data/storage/chroma` (API, UI de
Streamlit o scripts secundarios) y volver a correr `python run.py ingesta`.

### 10.3 Caracteres extraños en la salida de consola

**Solución:** definir `$env:PYTHONIOENCODING="utf-8"` en PowerShell (`run.py` ya
reconfigura `stdout` a UTF-8 al iniciar).

### 10.4 Error 404 o fallo de autenticación con Google Gemini API

**Causa:** `GEMINI_API_KEY` vacía/inválida o uso de un identificador retirado para cuentas
nuevas (por ejemplo `gemini-2.5-flash-lite` retorna HTTP 404 en cuentas nuevas desde
diciembre de 2026).
**Solución:** verificar que `.env` tenga `GEMINI_API_KEY` válida y `GEMINI_MODEL=gemini-3.5-flash-lite`,
y comprobar disponibilidad ejecutando `python -c "from mvp_sig.llm.provider import crear_proveedor; p = crear_proveedor('gemini'); print(p.modelo, p.disponible())"`.

### 10.5 Tiempos altos al activar `Docling`

**Causa:** la primera invocación de `EXTRACTOR_ENGINE=docling` carga en memoria modelos de
*layout* y OCR.
**Solución:** usar el valor por defecto `EXTRACTOR_ENGINE=nativo` para ingesta rápida en
CPU (`75,0 s` para 30 documentos IPM) y activar `docling` únicamente en documentos
complejos escaneados o con tablas multipágina.

### 10.6 Una exclusión desapareció tras mover el corpus

**Causa:** `data/catalog/exclusiones.json` ancla cada exclusión a la ruta absoluta del
archivo.
**Solución:** localizar el nuevo `id` con `python run.py evidencia --listar --origen corpus`
y volver a marcar la exclusión si la carpeta raíz del corpus fue trasladada.

---

## 11. Checklist de reproducibilidad (Fase 3.4 verificada)

```powershell
# 1. Entorno
ollama serve
ollama pull llama3.1:8b
ollama pull mxbai-embed-large
pip install -r requirements.txt
copy .env.example .env

# 2. Verificación de la suite unitaria (sin Ollama ni red)
python -m pytest
# Esperado: 363 passed

# 3. Ingesta del corpus piloto congelado IPM (75,0 s)
python run.py ingesta

# 4. Comprobaciones de estado y coherencia normativa
python run.py estado                       # 30 docs IPM · 471 fragmentos
python scripts\medir_coherencia.py         # 874/874 -> 100,0 % (F: 181/181)

# 5. Matriz curada de KPIs
python run.py kpis                         # 29 KPIs curados + derivados 9.1

# 6. Pruebas puntuales de humo (Ollama local y Google Gemini API)
python run.py diagnostico --limite 2 --proveedor ollama --modelo llama3.1:8b
python run.py diagnostico --limite 2 --proveedor gemini --modelo gemini-3.5-flash-lite

# 7. Verificación del flujo n8n
python run.py n8n                          # 5 nodos válidos (workflows/diagnostico_sig_n8n.json)
```

Valores de referencia verificados en Fase 3.4 sobre `corpus_piloto_30/` (IPM):

| Medida | Valor verificado |
|---|---|
| Documentos IPM ingeridos | `30 / 30` (`0` fallos; `30/30` SHA-256 exactos contra `Tabla E3`) |
| Fragmentos indexados | `471` (`mxbai-embed-large`, `1.024` dim, `75,0 s`) |
| Comprobación opcional `Docling` | `DOC-DIR-02.pdf`: `2` páginas, `11` bloques, `0` errores |
| Índice de coherencia normativa | `100,0 %` (`874/874`; comprobación `F`: `181/181`) |
| Catálogo de KPIs | `29` curados (`25` IPM + `4` gobernanza `SIG-G01` a `SIG-G04`) |
| Suite de pruebas unitarias | `363` pasan en `~42 s` (`0` fallos) |
| *Smoke test* `ollama/llama3.1:8b` (`2` req.) | `2/2 CUMPLE`, `100,0 %` trazabilidad, `53,3 s` media, `4.306 / 730` tokens, `0,00 USD` |
| *Smoke test* `gemini/gemini-3.5-flash-lite` (`2` req.) | `1 CUMPLE_PARCIAL` + `1 NO_CUMPLE` (alerta `R-03`), `1,98 s` media, `4.119 / 851` tokens, `0,003363 USD` lista (`0 USD` nivel gratuito) |
