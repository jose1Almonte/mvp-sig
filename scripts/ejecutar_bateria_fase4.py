"""Orquestador secuencial anti-suspensión para los 8 experimentos de Fase 4.

Ejecuta en serie toda la batería de Fase 4.1 y Fase 4.2 bajo protección nativa
de Windows contra suspensión por inactividad (`SetThreadExecutionState`), de
modo que las mediciones de latencia reflejen el desempeño real sin pausas del
sistema operativo ni competencia de CPU.

Uso::

    python scripts/ejecutar_bateria_fase4.py
"""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
import time
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from mvp_sig.evaluation.metrics import evaluar_recuperacion  # noqa: E402
from mvp_sig.knowledge.coherencia import medir_coherencia  # noqa: E402
from mvp_sig.knowledge.vectorstore import VectorStore  # noqa: E402
from mvp_sig.settings import PATHS  # noqa: E402

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def _activar_anti_suspension() -> bool:
    if sys.platform != "win32":
        return False
    res = ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    return bool(res)


def _restaurar_suspension() -> None:
    if sys.platform != "win32":
        return
    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)


def _serializar(obj):
    if is_dataclass(obj):
        return asdict(obj)
    if isinstance(obj, dict):
        return {k: _serializar(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serializar(x) for x in obj]
    return obj


def _correr_subproceso(nombre: str, cmd: list[str], salida_txt: Path | None = None) -> dict:
    print(f"\n>>> [{nombre}] {' '.join(cmd)}", flush=True)
    t_ini_iso = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(RAIZ),
        capture_output=(salida_txt is not None),
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    duracion = round(time.perf_counter() - t0, 3)
    t_fin_iso = datetime.now(timezone.utc).isoformat()
    if salida_txt is not None:
        salida_txt.parent.mkdir(parents=True, exist_ok=True)
        salida_txt.write_text(proc.stdout or "", encoding="utf-8")
        print(proc.stdout or "", flush=True)
        if proc.stderr:
            print(proc.stderr, file=sys.stderr, flush=True)
    if proc.returncode != 0:
        raise RuntimeError(f"El paso '{nombre}' falló con código {proc.returncode}")
    return {
        "paso": nombre,
        "inicio_utc": t_ini_iso,
        "fin_utc": t_fin_iso,
        "duracion_s": duracion,
        "returncode": proc.returncode,
    }


def _correr_funcion(nombre: str, fn) -> dict:
    print(f"\n>>> [{nombre}] ejecución interna", flush=True)
    t_ini_iso = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()
    fn()
    duracion = round(time.perf_counter() - t0, 3)
    t_fin_iso = datetime.now(timezone.utc).isoformat()
    return {
        "paso": nombre,
        "inicio_utc": t_ini_iso,
        "fin_utc": t_fin_iso,
        "duracion_s": duracion,
        "returncode": 0,
    }


def main() -> None:
    PATHS.reports.mkdir(parents=True, exist_ok=True)
    proteccion = _activar_anti_suspension()
    print("=" * 78)
    print("BATERÍA SECUENCIAL LIMPIA DE FASE 4 (IPM)")
    print(f"Protección anti-suspensión Windows: {proteccion}")
    print("=" * 78)

    pasos_log: list[dict] = []
    t_global = time.perf_counter()

    try:
        # 1. Coherencia normativa (txt + json)
        pasos_log.append(
            _correr_subproceso(
                "1_coherencia_txt",
                [sys.executable, "scripts/medir_coherencia.py"],
                PATHS.reports / "fase4_coherencia.txt",
            )
        )
        pasos_log.append(
            _correr_funcion(
                "1b_coherencia_json",
                lambda: (PATHS.reports / "fase4_coherencia.json").write_text(
                    json.dumps(_serializar(medir_coherencia()), ensure_ascii=False, indent=2),
                    encoding="utf-8",
                ),
            )
        )

        # 2. Comparativa nativo vs Docling (6 archivos)
        pasos_log.append(
            _correr_subproceso(
                "2_extraccion_nativo_vs_docling",
                [sys.executable, "scripts/experimento_extraccion.py"],
            )
        )

        # 3. Métricas base de recuperación (k=5)
        def _guardar_base() -> None:
            m = evaluar_recuperacion(VectorStore(), k=5)
            (PATHS.reports / "metricas_recuperacion_base.json").write_text(
                json.dumps(m, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        pasos_log.append(_correr_funcion("3_recuperacion_base", _guardar_base))

        # 4. Comparativa de embeddings (mxbai-embed-large, nomic-embed-text, bge-m3)
        pasos_log.append(
            _correr_subproceso(
                "4_embeddings",
                [sys.executable, "scripts/experimento_embeddings.py"],
            )
        )

        # 5. Sensibilidad a k y recuperación híbrida RRF
        pasos_log.append(
            _correr_subproceso(
                "5_recuperacion_k_rrf",
                [sys.executable, "scripts/experimento_recuperacion.py", "--k", "5", "10", "20", "50", "100"],
                PATHS.reports / "experimento_recuperacion.txt",
            )
        )

        # 6. ChromaDB vs Qdrant (471 vectores)
        pasos_log.append(
            _correr_subproceso(
                "6_bd_vectorial",
                [sys.executable, "scripts/experimento_bd_vectorial.py"],
            )
        )

        # 7. Fase 4.2: muestra estratificada 20 requisitos + benchmarking + costos
        pasos_log.append(
            _correr_subproceso(
                "7_fase4_2_evaluacion_brechas",
                [sys.executable, "scripts/experimento_fase4_2.py"],
            )
        )

        # 8. Validación reproducible n8n y regla R-03
        pasos_log.append(
            _correr_subproceso(
                "8_n8n_r03",
                [sys.executable, "scripts/experimento_n8n_r03.py"],
            )
        )

    finally:
        _restaurar_suspension()

    duracion_total = round(time.perf_counter() - t_global, 3)
    resumen = {
        "proteccion_anti_suspension": proteccion,
        "duracion_total_s": duracion_total,
        "pasos": pasos_log,
    }
    destino = PATHS.reports / "fase4_bateria_cronometraje.json"
    destino.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"BATERÍA COMPLETADA EN {duracion_total:.2f} s ({duracion_total / 60:.2f} min)")
    print(f"Cronometraje guardado en: {destino}")
    print("=" * 78)


if __name__ == "__main__":
    main()
