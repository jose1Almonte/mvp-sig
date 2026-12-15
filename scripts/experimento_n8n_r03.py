"""Validación reproducible del contrato n8n y la regla R-03 (Fase 4.2).

Comprueba:
1. Validación estructural del flujo exportable `workflows/diagnostico_sig_n8n.json` (5 nodos).
2. Construcción del payload a partir de un `InformeDiagnostico` real de IPM (Gemini).
3. Verificación de activación de la rama `NO_CUMPLE` (regla R-03).
4. Envío HTTP real contra un servidor receptor local efímero (HTTP 200).
5. Degradación no fatal (`RNF-02`) ante orquestador inalcanzable.

Uso::

    python scripts/experimento_n8n_r03.py
"""
from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from mvp_sig.integrations import n8n  # noqa: E402
from mvp_sig.settings import PATHS  # noqa: E402

ORGANIZACION = "Industrias Poliméricas Miranda, C.A. (IPM)"


def _evaluar_condicion_r03(flujo_json: dict, payload: dict) -> dict:
    """Evalúa la condición del nodo Switch/IF del flujo n8n sobre el payload real."""
    veredictos = payload.get("resumen", {}).get("veredictos", {})
    no_cumple_cnt = int(veredictos.get("NO_CUMPLE", 0))
    nodos_ramif = [
        n
        for n in flujo_json.get("nodes", [])
        if str(n.get("type", "")) in {"n8n-nodes-base.switch", "n8n-nodes-base.if"}
    ]
    reglas = (nodos_ramif[0].get("parameters", {}).get("rules", {}).get("values", [])) if nodos_ramif else []
    ramas = [r.get("outputKey") for r in reglas if r.get("outputKey")]
    return {
        "nodos_ramificacion_encontrados": len(nodos_ramif),
        "nombre_nodo_ramificacion": nodos_ramif[0].get("name") if nodos_ramif else "",
        "tipo_nodo_ramificacion": nodos_ramif[0].get("type") if nodos_ramif else "",
        "ramas_configuradas": ramas,
        "no_cumple_detectados": no_cumple_cnt,
        "activa_rama_alerta_r03": no_cumple_cnt > 0 and "No cumple" in ramas,
    }


def main() -> None:
    print("=" * 78)
    print("VALIDACIÓN DE ORQUESTACIÓN n8n Y REGLA R-03 (IPM)")
    print("=" * 78)

    validacion = n8n.validar_flujo()
    flujo_json = json.loads(n8n.ruta_flujo().read_text(encoding="utf-8"))
    print(f"  Flujo: {validacion}")

    ruta_bench = PATHS.reports / "benchmark_fase4.json"
    if not ruta_bench.exists():
        raise FileNotFoundError("Ejecuta primero scripts/experimento_fase4_2.py")
    datos_bench = json.loads(ruta_bench.read_text(encoding="utf-8"))

    corrida_gemini = next(
        (c for c in datos_bench.get("carridas", []) if c.get("proveedor") == "gemini" and c.get("resultados")),
        None,
    )
    if corrida_gemini is None:
        corrida_gemini = next(c for c in datos_bench.get("carridas", []) if c.get("resultados"))

    resumen = corrida_gemini["resumen"]
    informe_dict = {
        "generado": "2026-12-15T00:00:00Z",
        "proveedor": corrida_gemini["proveedor"],
        "modelo": corrida_gemini["modelo"],
        "organizacion": ORGANIZACION,
        "resumen_ejecutivo": "Validación experimental de orquestación n8n sobre muestra estratificada IPM.",
        "advertencias": [],
        "metricas": resumen,
        "resultados": corrida_gemini["resultados"],
    }

    payload = n8n.payload_diagnostico(informe_dict, resumen=True)
    eval_r03 = _evaluar_condicion_r03(flujo_json, payload)
    print(f"  Evaluación R-03: {eval_r03}")

    recibidos: list[dict] = []

    class ReceptorHandler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            largo = int(self.headers.get("Content-Length", "0"))
            cuerpo = self.rfile.read(largo)
            recibidos.append(json.loads(cuerpo.decode("utf-8")))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        def log_message(self, format, *args):  # noqa: A002
            return

    servidor = HTTPServer(("127.0.0.1", 0), ReceptorHandler)
    puerto = servidor.server_address[1]
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    try:
        url_local = f"http://127.0.0.1:{puerto}/webhook/sig-alerta"
        notif_ok = n8n.notificar(informe_dict, url=url_local, timeout=5)
    finally:
        servidor.shutdown()
        servidor.server_close()

    print(f"  Notificación HTTP local: {notif_ok.to_dict()}")

    notif_caido = n8n.notificar(informe_dict, url="http://127.0.0.1:9/webhook/sig-alerta", timeout=2)
    print(f"  Degradación no fatal RNF-02: {notif_caido.to_dict()}")

    salida = {
        "validacion_flujo": validacion,
        "origen_informe": f"{corrida_gemini['proveedor']}/{corrida_gemini['modelo']}",
        "resumen_payload": payload["resumen"],
        "evaluacion_r03": eval_r03,
        "envio_http_ok": {
            **notif_ok.to_dict(),
            "payload_recibido_evento": recibidos[0]["evento"] if recibidos else None,
            "resultados_recibidos": len(recibidos[0]["informe"]["resultados"]) if recibidos else 0,
        },
        "degradacion_no_fatal_rnf02": notif_caido.to_dict(),
    }

    destino = PATHS.reports / "experimento_n8n_r03.json"
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Informe guardado: {destino}")


if __name__ == "__main__":
    main()
