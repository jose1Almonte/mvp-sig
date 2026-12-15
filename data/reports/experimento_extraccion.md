# Comparativa de extraccion: nativo frente a Docling

Muestra representativa: 6 archivos congelados de IPM.

| Archivo | Fmt | Motor | Estado | Tiempo (s) | Bloques | Tablas | Chars limpios | Fragmentos |
|---|---|---|---|---:|---:|---:|---:|---:|
| DOC-DIR-02.pdf | PDF | nativo | OK | 1.762 | 2 | 0 | 6300 | 6 |
| DOC-DIR-02.pdf | PDF | docling | OK | 183.304 | 13 | 2 | 2812 | 13 |
| DOC-PROC-03.pdf | PDF | nativo | OK | 0.159 | 4 | 0 | 9419 | 10 |
| DOC-PROC-03.pdf | PDF | docling | OK | 2330.449 | 47 | 13 | 9794 | 46 |
| DOC-DIR-01.docx | DOCX | nativo | OK | 1.435 | 59 | 11 | 24473 | 62 |
| DOC-DIR-01.docx | DOCX | docling | OK | 5.236 | 59 | 11 | 24700 | 63 |
| DOC-AUD-04.docx | DOCX | nativo | OK | 0.153 | 22 | 6 | 6000 | 22 |
| DOC-AUD-04.docx | DOCX | docling | OK | 1.288 | 22 | 6 | 6086 | 22 |
| DOC-DIR-03.xlsx | XLSX | nativo | OK | 0.152 | 3 | 3 | 14326 | 16 |
| DOC-DIR-03.xlsx | XLSX | docling | OK | 0.532 | 11 | 9 | 29176 | 35 |
| DOC-DIR-05.xlsx | XLSX | nativo | OK | 0.056 | 2 | 2 | 10910 | 10 |
| DOC-DIR-05.xlsx | XLSX | docling | OK | 0.083 | 8 | 6 | 13321 | 18 |

## Resumen agregado por motor

| Motor | Exitos | Tiempo total (s) | Medio (s) | Medio sin 1.er archivo (s) | Bloques | Tablas | Fragmentos |
|---|---:|---:|---:|---:|---:|---:|---:|
| nativo | 6/6 | 3.717 | 0.620 | 0.391 | 92 | 22 | 126 |
| docling | 6/6 | 2520.892 | 420.149 | 467.518 | 160 | 47 | 197 |