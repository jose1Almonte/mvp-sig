# Comparativa de extraccion: nativo frente a Docling

Muestra representativa: 6 archivos congelados de IPM.

| Archivo | Fmt | Motor | Estado | Tiempo (s) | Bloques | Tablas | Chars limpios | Fragmentos |
|---|---|---|---|---:|---:|---:|---:|---:|
| DOC-DIR-02.pdf | PDF | nativo | OK | 1.741 | 2 | 0 | 6300 | 6 |
| DOC-DIR-02.pdf | PDF | docling | OK | 131.533 | 13 | 2 | 2812 | 13 |
| DOC-PROC-03.pdf | PDF | nativo | OK | 0.089 | 4 | 0 | 9419 | 10 |
| DOC-PROC-03.pdf | PDF | docling | OK | 42.203 | 47 | 13 | 9794 | 46 |
| DOC-DIR-01.docx | DOCX | nativo | OK | 0.113 | 59 | 11 | 24473 | 62 |
| DOC-DIR-01.docx | DOCX | docling | OK | 0.497 | 59 | 11 | 24700 | 63 |
| DOC-AUD-04.docx | DOCX | nativo | OK | 0.028 | 22 | 6 | 6000 | 22 |
| DOC-AUD-04.docx | DOCX | docling | OK | 0.173 | 22 | 6 | 6086 | 22 |
| DOC-DIR-03.xlsx | XLSX | nativo | OK | 0.032 | 3 | 3 | 14326 | 16 |
| DOC-DIR-03.xlsx | XLSX | docling | OK | 0.050 | 11 | 9 | 29176 | 35 |
| DOC-DIR-05.xlsx | XLSX | nativo | OK | 0.024 | 2 | 2 | 10910 | 10 |
| DOC-DIR-05.xlsx | XLSX | docling | OK | 0.032 | 8 | 6 | 13321 | 18 |

## Resumen agregado por motor

| Motor | Exitos | Tiempo total (s) | Medio (s) | Medio sin 1.er archivo (s) | Bloques | Tablas | Fragmentos |
|---|---:|---:|---:|---:|---:|---:|---:|
| nativo | 6/6 | 2.027 | 0.338 | 0.057 | 92 | 22 | 126 |
| docling | 6/6 | 174.488 | 29.081 | 8.591 | 160 | 47 | 197 |