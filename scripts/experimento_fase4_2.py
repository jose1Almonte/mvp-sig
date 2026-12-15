"""Evaluación experimental de Fase 4.2 sobre el corpus piloto de IPM.

Ejecuta una muestra estratificada fija de 20 requisitos de las tres normas
(11 vinculados a las 10 brechas sembradas más la cláusula 9.1.3 de ISO 9001,
y 9 controles CUMPLE equilibrados entre ISO 9001, ISO 14001 e ISO 45001)
sobre los modelos configurados, registrando:

1. Detección de brechas (sensibilidad, especificidad, exactitud binaria y
   concordancia en 3 clases).
2. Trazabilidad requisito-evidencia (R-01), tasa de citas verificadas y
   degradaciones aplicadas.
3. Latencia desagregada de recuperación vectorial (ms) frente a generación
   LLM (s) para RNF-01.
4. Benchmarking estándar (CSV, Markdown y JSON) y cuadro de costo-efectividad
   (VE) para responder la Pregunta de investigación n.º 4.

Uso::

    python scripts/experimento_fase4_2.py
"""
from __future__ import annotations

import argparse
import ctypes
import json
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from mvp_sig.diagnosis.engine import EvidenciaCitada, MotorDiagnostico, ResultadoDiagnostico  # noqa: E402
from mvp_sig.evaluation.benchmark import (  # noqa: E402
    CorridaBenchmark,
    exportar_benchmark_csv,
    exportar_benchmark_json,
    exportar_benchmark_markdown,
    exportar_costo_efectividad,
    motivo_no_disponible,
)
from mvp_sig.evaluation.metrics import evaluar_diagnostico  # noqa: E402
from mvp_sig.knowledge.requirements import Requisito  # noqa: E402
from mvp_sig.knowledge.vectorstore import VectorStore  # noqa: E402
from mvp_sig.llm.provider import crear_proveedor  # noqa: E402
from mvp_sig.pipeline import Pipeline  # noqa: E402
from mvp_sig.settings import PATHS, RETRIEVAL  # noqa: E402


@dataclass(frozen=True)
class CasoEstratificado:
    requisito_id: str
    documento_esperado: str
    veredicto_esperado: str  # CUMPLE | CUMPLE_PARCIAL | NO_CUMPLE
    tipo_caso: str  # brecha | cumple


MUESTRA_20: tuple[CasoEstratificado, ...] = (
    # 11 brechas sembradas (10 documentos con brecha de Tabla E3 + 9.1.3 Tabla E4)
    CasoEstratificado("ISO9001-8.6", "DOC-PROC-02.pdf", "CUMPLE_PARCIAL", "brecha"),
    CasoEstratificado("ISO9001-9.1.2", "DOC-AUD-06.pdf", "CUMPLE_PARCIAL", "brecha"),
    CasoEstratificado("ISO9001-9.1.3", "SIN_DOCUMENTO_DEDICADO", "NO_CUMPLE", "brecha"),
    CasoEstratificado("ISO9001-9.3.1", "DOC-REG-06.docx", "CUMPLE_PARCIAL", "brecha"),
    CasoEstratificado("ISO14001-6.1.2", "DOC-DIR-05.xlsx", "CUMPLE_PARCIAL", "brecha"),
    CasoEstratificado("ISO14001-8.1-1", "DOC-PROC-03.pdf", "NO_CUMPLE", "brecha"),
    CasoEstratificado("ISO14001-8.2", "DOC-REG-05.docx", "CUMPLE_PARCIAL", "brecha"),
    CasoEstratificado("ISO14001-9.1.1", "DOC-REG-04.pdf", "NO_CUMPLE", "brecha"),
    CasoEstratificado("ISO45001-7.2", "DOC-REG-08.pdf", "CUMPLE_PARCIAL", "brecha"),
    CasoEstratificado("ISO45001-8.1.2", "DOC-REG-03.pdf", "NO_CUMPLE", "brecha"),
    CasoEstratificado("ISO45001-10.2-1", "DOC-AUD-04.docx", "NO_CUMPLE", "brecha"),
    # 9 controles CUMPLE (3 por norma)
    CasoEstratificado("ISO9001-4.3", "DOC-DIR-01.docx", "CUMPLE", "cumple"),
    CasoEstratificado("ISO9001-5.2.1", "DOC-DIR-02.pdf", "CUMPLE", "cumple"),
    CasoEstratificado("ISO9001-8.5.1", "DOC-PROC-01.pdf", "CUMPLE", "cumple"),
    CasoEstratificado("ISO14001-5.2", "DOC-DIR-02.pdf", "CUMPLE", "cumple"),
    CasoEstratificado("ISO14001-6.1.3", "DOC-REG-07.xlsx", "CUMPLE", "cumple"),
    CasoEstratificado("ISO14001-10.2", "DOC-AUD-03.pdf", "CUMPLE", "cumple"),
    CasoEstratificado("ISO45001-6.1.2.1-1", "DOC-DIR-04.xlsx", "CUMPLE", "cumple"),
    CasoEstratificado("ISO45001-8.1.1", "DOC-PROC-04.docx", "CUMPLE", "cumple"),
    CasoEstratificado("ISO45001-9.2.2", "DOC-AUD-01.docx", "CUMPLE", "cumple"),
)

MODELOS_FASE4: tuple[tuple[str, str, float], ...] = (
    ("gemini", "gemini-3.5-flash-lite", 3.0),
    ("ollama", "gpt-oss:120b-cloud", 0.0),
    ("ollama", "llama3.2:latest", 0.0),
    ("ollama", "llama3.1:8b", 0.0),
)

_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x00000001
_ESPERAS_REINTENTO_EXTERNO = (6.0, 12.0, 20.0)


def _es_error_transitorio(err: str | None) -> bool:
    if not err:
        return False
    txt = str(err)
    return any(tok in txt for tok in ("503", "429", "ReadTimeout", "Service Unavailable", "Too Many Requests"))


def _reconstruir_corrida(entrada: dict) -> CorridaBenchmark:
    c = CorridaBenchmark(
        proveedor=entrada["proveedor"],
        modelo=entrada["modelo"],
        error=entrada.get("error"),
        segundos=float((entrada.get("resumen") or {}).get("segundos_total") or 0.0),
    )
    for r in entrada.get("resultados", []):
        evs = [
            EvidenciaCitada(
                ref=e.get("ref", ""),
                fragmento_id=e.get("fragmento_id", ""),
                documento=e.get("documento", ""),
                pagina=e.get("pagina"),
                seccion=e.get("seccion", ""),
                cita=e.get("cita", ""),
                verificada=bool(e.get("verificada", False)),
                puntaje=float(e.get("puntaje") or 0.0),
                motivo_fallo=e.get("motivo_fallo", ""),
            )
            for e in r.get("evidencias", [])
        ]
        c.resultados.append(
            ResultadoDiagnostico(
                requisito_id=r["requisito_id"],
                norma=r["norma"],
                clausula=r["clausula"],
                ambito=r["ambito"],
                requisito_texto=r["requisito_texto"],
                veredicto=r["veredicto"],
                confianza=float(r.get("confianza") or 0.0),
                confianza_evidence=float(r.get("confianza_evidence") or 0.0),
                justificacion=r.get("justificacion", ""),
                evidencia=evs,
                hallazgo=r.get("hallazgo", ""),
                severidad=r.get("severidad", ""),
                recomendacion=r.get("recomendacion", ""),
                fragmentos_recuperados=list(r.get("fragmentos_recuperados", [])),
                mejor_puntaje=float(r.get("mejor_puntaje") or 0.0),
                latencia_s=float(r.get("latencia_s") or 0.0),
                tokens_entrada=int(r.get("tokens_entrada") or 0),
                tokens_salida=int(r.get("tokens_salida") or 0),
                costo_usd=float(r.get("costo_usd") or 0.0),
                modelo=r.get("modelo", ""),
                proveedor=r.get("proveedor", ""),
                error=r.get("error"),
            )
        )
    return c


def _cargar_muestra(pipeline: Pipeline) -> list[tuple[CasoEstratificado, Requisito]]:
    requisitos = pipeline.cargar_requisitos()
    por_id = {r.id: r for r in requisitos}
    pares: list[tuple[CasoEstratificado, Requisito]] = []
    faltantes = [c.requisito_id for c in MUESTRA_20 if c.requisito_id not in por_id]
    if faltantes:
        raise KeyError(f"Requisitos de muestra no encontrados en catalogo: {faltantes}")
    for c in MUESTRA_20:
        pares.append((c, por_id[c.requisito_id]))
    return pares


def _medir_latencia_recuperacion(store: VectorStore, pares: list[tuple[CasoEstratificado, Requisito]]) -> dict:
    from mvp_sig.knowledge.vectorstore import filtro_ambito

    def _consultar(req: Requisito) -> float:
        consulta = f"{req.norma} {req.clausula}. {req.texto}"
        transversal = req.metadatos.get("ambito_transversal", False)
        ambitos = ["calidad", "ambiente", "seguridad", "integral"] if transversal else [req.ambito]
        t0 = time.perf_counter()
        store.buscar(
            VectorStore.EVIDENCIAS,
            consulta,
            k=RETRIEVAL.top_k,
            where=filtro_ambito(ambitos) if not transversal else None,
            score_min=RETRIEVAL.score_min,
            ambitos_aceptados=set(ambitos) if transversal else None,
        )
        return (time.perf_counter() - t0) * 1000.0

    # Consulta previa de calentamiento para aislar la carga inicial en frío de Ollama.
    calentamiento_ms = _consultar(pares[0][1])
    muestras_ms: list[float] = [_consultar(req) for _, req in pares]
    return {
        "consultas": len(muestras_ms),
        "calentamiento_ms": round(calentamiento_ms, 2),
        "media_ms": round(statistics.fmean(muestras_ms), 2),
        "mediana_ms": round(statistics.median(muestras_ms), 2),
        "min_ms": round(min(muestras_ms), 2),
        "max_ms": round(max(muestras_ms), 2),
    }


def _analizar_brechas(
    pares: list[tuple[CasoEstratificado, Requisito]],
    resultados: list[ResultadoDiagnostico],
) -> dict:
    vp = fn = vn = fp = exactos = degradados_r01 = errores_req = 0
    severidades: dict[str, int] = {}
    detalle: list[dict] = []

    for (caso, _req), res in zip(pares, resultados):
        if res.error:
            errores_req += 1
        es_brecha_real = caso.tipo_caso == "brecha"
        detecta_brecha = res.veredicto in {"NO_CUMPLE", "CUMPLE_PARCIAL"}
        if es_brecha_real and detecta_brecha:
            vp += 1
        elif es_brecha_real and not detecta_brecha:
            fn += 1
        elif not es_brecha_real and not detecta_brecha:
            vn += 1
        else:
            fp += 1

        if res.veredicto == caso.veredicto_esperado:
            exactos += 1
        if "R-01" in (res.hallazgo or "") or (
            res.confianza <= 0.40 and any(not e.verificada for e in res.evidencia)
        ):
            degradados_r01 += 1
        sev = (res.severidad or "sin_especificar").lower()
        severidades[sev] = severidades.get(sev, 0) + 1

        detalle.append(
            {
                "requisito_id": res.requisito_id,
                "norma": res.norma,
                "clausula": res.clausula,
                "tipo_caso": caso.tipo_caso,
                "documento_esperado": caso.documento_esperado,
                "veredicto_esperado": caso.veredicto_esperado,
                "veredicto_obtenido": res.veredicto,
                "acierto_binario": (es_brecha_real == detecta_brecha),
                "acierto_exacto": (res.veredicto == caso.veredicto_esperado),
                "confianza": round(res.confianza, 3),
                "traza_verificada": res.traza_verificada,
                "citas_verificadas": sum(1 for e in res.evidencia if e.verificada),
                "citas_totales": len(res.evidencia),
                "severidad": res.severidad,
                "latencia_s": round(res.latencia_s, 3),
                "tokens_entrada": res.tokens_entrada,
                "tokens_salida": res.tokens_salida,
                "costo_usd": round(res.costo_usd, 6),
                "error": res.error,
                "documentos_citados": [e.documento for e in res.evidencia],
            }
        )

    total_brechas = vp + fn
    total_cumple = vn + fp
    total = len(resultados)
    latencias = [float(r.latencia_s) for r in resultados]
    return {
        "vp_brechas_detectadas": vp,
        "fn_brechas_omitidas": fn,
        "vn_cumple_correctos": vn,
        "fp_falsas_alarmas": fp,
        "sensibilidad_brechas": round(vp / total_brechas, 4) if total_brechas else 0.0,
        "especificidad_cumple": round(vn / total_cumple, 4) if total_cumple else 0.0,
        "exactitud_binaria": round((vp + vn) / total, 4) if total else 0.0,
        "concordancia_3_clases": round(exactos / total, 4) if total else 0.0,
        "latencia_media_s": round(statistics.fmean(latencias), 3) if latencias else 0.0,
        "latencia_mediana_s": round(statistics.median(latencias), 3) if latencias else 0.0,
        "degradados_r01": degradados_r01,
        "errores_por_requisito": errores_req,
        "severidades": severidades,
        "detalle": detalle,
    }


def _guardar_estado(
    ruta_json: Path,
    pares: list[tuple[CasoEstratificado, Requisito]],
    latencia_vec: dict,
    resumen_modelos: list[dict],
) -> None:
    datos = {
        "muestra": {
            "total": len(pares),
            "brechas": sum(1 for c, _ in pares if c.tipo_caso == "brecha"),
            "controles_cumple": sum(1 for c, _ in pares if c.tipo_caso == "cumple"),
        },
        "recuperacion_vectorial_rnf01": latencia_vec,
        "modelos": resumen_modelos,
    }
    ruta_json.parent.mkdir(parents=True, exist_ok=True)
    ruta_json.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--solo-gemini",
        action="store_true",
        help="Re-ejecuta únicamente gemini/gemini-3.5-flash-lite y conserva las corridas limpias previas del resto.",
    )
    args = parser.parse_args()

    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(_ES_CONTINUOUS | _ES_SYSTEM_REQUIRED)

    try:
        _ejecutar(solo_gemini=args.solo_gemini)
    finally:
        if sys.platform == "win32":
            ctypes.windll.kernel32.SetThreadExecutionState(_ES_CONTINUOUS)


def _ejecutar(*, solo_gemini: bool = False) -> None:
    print("=" * 78)
    print("EVALUACIÓN EXPERIMENTAL FASE 4.2 (MUESTRA ESTRATIFICADA 20 REQUISITOS IPM)")
    print("=" * 78)

    pipeline = Pipeline()
    total_catalogo = len(pipeline.cargar_requisitos())
    pares = _cargar_muestra(pipeline)
    requisitos = [req for _, req in pares]

    ruta_json = PATHS.reports / "fase4_2_evaluacion_brechas.json"
    ruta_bjson = PATHS.reports / "benchmark_fase4.json"

    prev_bench_por_etiqueta: dict[str, dict] = {}
    prev_brechas_por_etiqueta: dict[str, dict] = {}
    lat_vec = None
    if solo_gemini and ruta_bjson.exists() and ruta_json.exists():
        datos_b = json.loads(ruta_bjson.read_text(encoding="utf-8"))
        for c in datos_b.get("carridas", []):
            prev_bench_por_etiqueta[f"{c['proveedor']}/{c['modelo']}"] = c
        datos_br = json.loads(ruta_json.read_text(encoding="utf-8"))
        lat_vec = datos_br.get("recuperacion_vectorial_rnf01")
        for m in datos_br.get("modelos", []):
            prev_brechas_por_etiqueta[m["etiqueta"]] = m

    print(f"  Catálogo vigente: {total_catalogo} requisitos | Muestra: {len(pares)} (11 brechas + 9 controles)")
    if lat_vec is None:
        lat_vec = _medir_latencia_recuperacion(pipeline.store, pares)
    print(f"  Recuperación vectorial RNF-01: media={lat_vec['media_ms']} ms (mediana={lat_vec['mediana_ms']} ms)")

    corridas: list[CorridaBenchmark] = []
    resumen_modelos: list[dict] = []

    for proveedor, modelo, pausa_s in MODELOS_FASE4:
        etiqueta = f"{proveedor}/{modelo}"
        if solo_gemini and proveedor != "gemini" and etiqueta in prev_bench_por_etiqueta and etiqueta in prev_brechas_por_etiqueta:
            print(f"\n=== Conservando corrida limpia previa de {etiqueta} ===", flush=True)
            corridas.append(_reconstruir_corrida(prev_bench_por_etiqueta[etiqueta]))
            resumen_modelos.append(prev_brechas_por_etiqueta[etiqueta])
            _guardar_estado(ruta_json, pares, lat_vec, resumen_modelos)
            continue

        print(f"\n=== Evaluando {etiqueta} ===", flush=True)
        corrida = CorridaBenchmark(proveedor=proveedor, modelo=modelo)
        reintentos_externos = 0
        try:
            llm = crear_proveedor(proveedor, modelo)
            if not llm.disponible():
                corrida.error = motivo_no_disponible(proveedor, modelo)
                print(f"  [omitido] {corrida.error}", flush=True)
                corridas.append(corrida)
                resumen_modelos.append(
                    {"etiqueta": etiqueta, "estado": "no_disponible", "error": corrida.error}
                )
                _guardar_estado(ruta_json, pares, lat_vec, resumen_modelos)
                continue

            motor = MotorDiagnostico(pipeline.store, llm, top_k=RETRIEVAL.top_k)

            # Para modelos cloud externos opcionales (gpt-oss:120b-cloud), verificar primero 1 llamada.
            t_inicio = time.perf_counter()
            if modelo == "gpt-oss:120b-cloud":
                r0 = motor.evaluar_requisito(requisitos[0])
                if r0.error:
                    corrida.error = f"Fallo en nube Ollama en primer requisito: {r0.error}"
                    print(f"  [omitido] {corrida.error}", flush=True)
                    corridas.append(corrida)
                    resumen_modelos.append(
                        {"etiqueta": etiqueta, "estado": "error_nube", "error": corrida.error}
                    )
                    _guardar_estado(ruta_json, pares, lat_vec, resumen_modelos)
                    continue
                corrida.resultados.append(r0)
                print(
                    f"  [ 1/{len(requisitos)}] {requisitos[0].id:<20} {r0.veredicto:<14} "
                    f"traza={'S' if r0.traza_verificada else 'N'} ({r0.latencia_s:.1f}s)",
                    flush=True,
                )
                inicio_idx = 1
            else:
                inicio_idx = 0

            for idx in range(inicio_idx, len(requisitos)):
                if pausa_s > 0 and idx > 0:
                    time.sleep(pausa_s)
                req = requisitos[idx]
                res = motor.evaluar_requisito(req)
                if proveedor == "gemini" and _es_error_transitorio(res.error):
                    for espera in _ESPERAS_REINTENTO_EXTERNO:
                        print(
                            f"    [reintento externo] {req.id} tras fallo transitorio; esperando {espera:.0f}s...",
                            flush=True,
                        )
                        time.sleep(espera)
                        res2 = motor.evaluar_requisito(req)
                        if not res2.error:
                            reintentos_externos += 1
                            res = res2
                            break
                        res = res2
                corrida.resultados.append(res)
                print(
                    f"  [{idx + 1:>2}/{len(requisitos)}] {req.id:<20} {res.veredicto:<14} "
                    f"traza={'S' if res.traza_verificada else 'N'} ({res.latencia_s:.1f}s)"
                    + (f" ERR={res.error}" if res.error else ""),
                    flush=True,
                )
            corrida.segundos = time.perf_counter() - t_inicio

            metricas_diag = evaluar_diagnostico(corrida.resultados)
            brechas = _analizar_brechas(pares, corrida.resultados)
            brechas["reintentos_externos_recuperados"] = reintentos_externos
            corridas.append(corrida)
            resumen_modelos.append(
                {
                    "etiqueta": etiqueta,
                    "estado": "ok",
                    "segundos_total": round(corrida.segundos, 2),
                    "metricas_diagnostico": metricas_diag,
                    "resumen_benchmark": corrida.resumen(),
                    "analisis_brechas": brechas,
                }
            )
            _guardar_estado(ruta_json, pares, lat_vec, resumen_modelos)

        except Exception as exc:  # noqa: BLE001
            corrida.error = f"{type(exc).__name__}: {exc}"
            print(f"  [error] {corrida.error}", flush=True)
            corridas.append(corrida)
            resumen_modelos.append(
                {"etiqueta": etiqueta, "estado": "error", "error": corrida.error}
            )
            _guardar_estado(ruta_json, pares, lat_vec, resumen_modelos)

    # Exportar informes estándar de benchmarking y costo-efectividad
    ruta_csv = exportar_benchmark_csv(corridas, PATHS.reports / "benchmark_fase4.csv")
    ruta_md = exportar_benchmark_markdown(corridas, PATHS.reports / "benchmark_fase4.md")
    ruta_bjson = exportar_benchmark_json(corridas, PATHS.reports / "benchmark_fase4.json")
    ruta_coste = exportar_costo_efectividad(
        corridas,
        PATHS.reports / "costo_efectividad_fase4.md",
        requisitos_totales=total_catalogo,
    )

    # Generar resumen Markdown específico de brechas
    lineas_md = [
        "# Evaluacion de Fase 4.2 sobre muestra estratificada IPM (20 requisitos)",
        "",
        f"- Recuperacion vectorial promedio (RNF-01): {lat_vec['media_ms']} ms (mediana {lat_vec['mediana_ms']} ms).",
        "",
        "| Modelo | Estado | VP (11) | FN | VN (9) | FP | Sensibilidad | Especificidad | Exact. bin. | Trazab. R-01 | Latencia (s) | Costo corrida (USD) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in resumen_modelos:
        if m.get("estado") != "ok":
            lineas_md.append(f"| {m['etiqueta']} | {m['estado']} ({m.get('error','')}) | - | - | - | - | - | - | - | - | - | - |")
            continue
        b = m["analisis_brechas"]
        rb = m["resumen_benchmark"]
        lineas_md.append(
            f"| {m['etiqueta']} | ok | {b['vp_brechas_detectadas']} | {b['fn_brechas_omitidas']} | "
            f"{b['vn_cumple_correctos']} | {b['fp_falsas_alarmas']} | "
            f"{b['sensibilidad_brechas']*100:.1f}% | {b['especificidad_cumple']*100:.1f}% | "
            f"{b['exactitud_binaria']*100:.1f}% | {rb['tasa_trazabilidad_verificada']*100:.1f}% | "
            f"{rb['latencia_media_s']:.2f} | {rb['costo_usd_total']:.6f} |"
        )
    ruta_brechas_md = PATHS.reports / "fase4_2_evaluacion_brechas.md"
    ruta_brechas_md.write_text("\n".join(lineas_md), encoding="utf-8")

    print("\nArchivos generados:")
    for p in (ruta_json, ruta_brechas_md, ruta_csv, ruta_md, ruta_bjson, ruta_coste):
        print(f"  {p}")


if __name__ == "__main__":
    main()
