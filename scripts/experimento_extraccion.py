"""Comparación de extractores de documentos: nativo frente a Docling (Fase 4.1).

Evalúa una muestra representativa de 6 archivos congelados del corpus piloto
de IPM (2 PDF, 2 DOCX, 2 XLSX) con `EXTRACTOR_ENGINE="nativo"` y `"docling"`,
midiendo tiempo de extracción, bloques brutos, bloques de tabla, caracteres
brutos, caracteres limpios y fragmentos generados por el segmentador, sin
modificar el corpus ni escribir en la base vectorial de producción.

Uso::

    python scripts/experimento_extraccion.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from mvp_sig.ingestion.cleaner import limpiar_documento, segmentar_bloque  # noqa: E402
from mvp_sig.ingestion.extractors import _docling_disponible, extract_documento  # noqa: E402
from mvp_sig.settings import CORPUS_EVIDENCIAS, PATHS  # noqa: E402

MUESTRA_ARCHIVOS = [
    ("DOC-DIR-02.pdf", "PDF", "CUMPLE"),
    ("DOC-PROC-03.pdf", "PDF", "NO_CUMPLE"),
    ("DOC-DIR-01.docx", "DOCX", "CUMPLE"),
    ("DOC-AUD-04.docx", "DOCX", "NO_CUMPLE"),
    ("DOC-DIR-03.xlsx", "XLSX", "CUMPLE"),
    ("DOC-DIR-05.xlsx", "XLSX", "CUMPLE_PARCIAL"),
]


def _medir_motor(ruta: Path, motor: str) -> dict:
    t0 = time.perf_counter()
    doc = extract_documento(ruta, motor=motor)
    segundos = time.perf_counter() - t0

    if not doc.ok:
        return {
            "motor": motor,
            "ok": False,
            "error": doc.error or "sin contenido extraído",
            "segundos": round(segundos, 3),
            "paginas": doc.paginas,
            "bloques_brutos": 0,
            "bloques_tabla": 0,
            "caracteres_brutos": 0,
            "caracteres_limpios": 0,
            "fragmentos_chunker": 0,
        }

    bloques_tabla = sum(1 for b in doc.bloques if b.tabla)
    chars_brutos = sum(len(b.texto) for b in doc.bloques)

    bloques_limpios = limpiar_documento(doc)
    chars_limpios = sum(len(b.texto) for b in bloques_limpios)
    fragmentos = []
    for b in bloques_limpios:
        fragmentos.extend(
            segmentar_bloque(
                b.texto,
                b,
                documento=doc.nombre,
                ruta=str(ruta),
                tipo=doc.tipo,
                offset=len(fragmentos),
            )
        )

    return {
        "motor": motor,
        "ok": True,
        "error": None,
        "segundos": round(segundos, 3),
        "paginas": doc.paginas,
        "bloques_brutos": len(doc.bloques),
        "bloques_tabla": bloques_tabla,
        "caracteres_brutos": chars_brutos,
        "caracteres_limpios": chars_limpios,
        "fragmentos_chunker": len(fragmentos),
    }


def main() -> None:
    print("=" * 78)
    print("COMPARATIVA DE EXTRACCIÓN: NATIVO FRENTE A DOCLING (MUESTRA 6 ARCHIVOS IPM)")
    print("=" * 78)
    print(f"  Corpus: {CORPUS_EVIDENCIAS}")
    print(f"  Docling disponible: {_docling_disponible()}")

    registros: list[dict] = []
    for i, (nombre, formato, veredicto_esp) in enumerate(MUESTRA_ARCHIVOS, start=1):
        ruta = CORPUS_EVIDENCIAS / nombre
        if not ruta.exists():
            raise FileNotFoundError(f"Archivo de muestra no encontrado: {ruta}")

        print(f"\n  [{i}/{len(MUESTRA_ARCHIVOS)}] {nombre} ({formato}, {veredicto_esp})")
        res_nativo = _medir_motor(ruta, "nativo")
        print(
            f"    nativo : ok={res_nativo['ok']}  {res_nativo['segundos']:.3f}s  "
            f"bloques={res_nativo['bloques_brutos']} (tablas={res_nativo['bloques_tabla']})  "
            f"frag={res_nativo['fragmentos_chunker']}"
        )
        res_docling = _medir_motor(ruta, "docling")
        print(
            f"    docling: ok={res_docling['ok']}  {res_docling['segundos']:.3f}s  "
            f"bloques={res_docling['bloques_brutos']} (tablas={res_docling['bloques_tabla']})  "
            f"frag={res_docling['fragmentos_chunker']}"
            + (f"  err={res_docling['error']}" if res_docling["error"] else "")
        )

        registros.append(
            {
                "archivo": nombre,
                "formato": formato,
                "veredicto_esperado": veredicto_esp,
                "bytes": ruta.stat().st_size,
                "nativo": res_nativo,
                "docling": res_docling,
            }
        )

    resumen = {}
    for motor in ("nativo", "docling"):
        ok_items = [r[motor] for r in registros if r[motor]["ok"]]
        tiempos = [r[motor]["segundos"] for r in registros]
        tiempos_sin_primero = tiempos[1:] if len(tiempos) > 1 else tiempos
        resumen[motor] = {
            "archivos_evaluados": len(registros),
            "archivos_ok": len(ok_items),
            "tiempo_total_s": round(sum(tiempos), 3),
            "tiempo_medio_s": round(sum(tiempos) / len(tiempos), 3),
            "tiempo_primer_archivo_s": tiempos[0] if tiempos else 0.0,
            "tiempo_medio_sin_calentamiento_s": round(
                sum(tiempos_sin_primero) / len(tiempos_sin_primero), 3
            ),
            "bloques_brutos_total": sum(r[motor]["bloques_brutos"] for r in registros),
            "bloques_tabla_total": sum(r[motor]["bloques_tabla"] for r in registros),
            "caracteres_brutos_total": sum(r[motor]["caracteres_brutos"] for r in registros),
            "caracteres_limpios_total": sum(r[motor]["caracteres_limpios"] for r in registros),
            "fragmentos_total": sum(r[motor]["fragmentos_chunker"] for r in registros),
        }

    salida = {
        "corpus": str(CORPUS_EVIDENCIAS),
        "docling_disponible": _docling_disponible(),
        "nota_calentamiento": (
            "En Docling, el primer archivo incluye la carga perezosa de modelos en memoria "
            "(DocumentConverter), por lo que se reporta tambien el promedio excluyendo el primer archivo."
        ),
        "resumen": resumen,
        "detalle": registros,
    }

    destino_json = PATHS.reports / "experimento_extraccion.json"
    destino_json.parent.mkdir(parents=True, exist_ok=True)
    destino_json.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")

    lineas = [
        "# Comparativa de extraccion: nativo frente a Docling",
        "",
        f"Muestra representativa: {len(registros)} archivos congelados de IPM.",
        "",
        "| Archivo | Fmt | Motor | Estado | Tiempo (s) | Bloques | Tablas | Chars limpios | Fragmentos |",
        "|---|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in registros:
        for motor in ("nativo", "docling"):
            m = r[motor]
            est = "OK" if m["ok"] else f"Error: {m['error']}"
            lineas.append(
                f"| {r['archivo']} | {r['formato']} | {motor} | {est} | {m['segundos']:.3f} | "
                f"{m['bloques_brutos']} | {m['bloques_tabla']} | {m['caracteres_limpios']} | {m['fragmentos_chunker']} |"
            )

    lineas += [
        "",
        "## Resumen agregado por motor",
        "",
        "| Motor | Exitos | Tiempo total (s) | Medio (s) | Medio sin 1.er archivo (s) | Bloques | Tablas | Fragmentos |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for motor in ("nativo", "docling"):
        s = resumen[motor]
        lineas.append(
            f"| {motor} | {s['archivos_ok']}/{s['archivos_evaluados']} | {s['tiempo_total_s']:.3f} | "
            f"{s['tiempo_medio_s']:.3f} | {s['tiempo_medio_sin_calentamiento_s']:.3f} | "
            f"{s['bloques_brutos_total']} | {s['bloques_tabla_total']} | {s['fragmentos_total']} |"
        )

    destino_md = PATHS.reports / "experimento_extraccion.md"
    destino_md.write_text("\n".join(lineas), encoding="utf-8")
    print(f"\n  Informe JSON: {destino_json}")
    print(f"  Informe MD  : {destino_md}")


if __name__ == "__main__":
    main()
