"""Catálogo de evidencias: registro documental y clasificación por ámbito SIG.

Implementa la "metodología documental de evidencias" (fase 3.1 del
anteproyecto): cada documento se registra con metadatos, responsable y tipo, y
se clasifica por el ámbito del SIG al que sirve como evidencia.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from mvp_sig.utils.text import normalizar, truncar

# --------------------------------------------------------------------------- #
# Léxico de clasificación por ámbito
# --------------------------------------------------------------------------- #
KEYWORDS: dict[str, tuple[str, ...]] = {
    "calidad": (
        "calidad", "auditoria interna", "no conformidad", "accion correctiva",
        "control de documentos", "control de registros", "revision por la direccion",
        "revision por la gerencia", "mapa de procesos", "caracterizacion de proceso",
        "satisfaccion del cliente", "encuesta de satisfaccion", "quejas", "postventa",
        "listado maestro", "manual del sistema", "manual de calidad", "alcance del sistema",
        "objetivos del sistema", "indicador", "kpi", "planificacion de requisitos",
        "producto no conforme", "control de producto", "cumplimiento de requisitos",
        "auditoria", "certificacion", "organigrama", "partes interesadas",
        "gestion documental", "informes de gestion", "calibracion", "metrolog",
        "proveedores", "soplado", "inyectoras", "cpk", "smed", "molde", "pet", "hdpe",
    ),
    "ambiente": (
        "ambiental", "ambiente", "aspecto ambiental", "impacto ambiental",
        "aspectos e impactos", "residuo", "residuos peligrosos", "residuos no peligrosos",
        "almacen ecologico", "emision", "emisiones", "calidad de aire", "gases",
        "vertido", "vertidos", "agua", "energia", "consumo de agua", "ahorro de energia",
        "huella de carbono", "residuos solidos", "compostaje", "reciclaje", "scrap",
        "requisitos legales ambientales", "plan de manejo ambiental", "monitoreo ambiental",
        "sustancias quimicas", "derrame", "msds",
    ),
    "seguridad": (
        "seguridad y salud", "sst", "salud ocupacional", "seguridad industrial",
        "riesgo", "peligro", "matriz de peligros", "identificacion de peligros", "iper",
        "accidente", "incidente", "investigacion de accident", "reporte de actos",
        "condiciones inseguras", "pve", "evaluacion de riesgo psicosocial",
        "epp", "epi", "botiquin", "extintor", "simulacro", "evacuacion",
        "plan de contingencia", "emergencia", "capacitacion", "entrenamiento",
        "medico ocupacional", "examen medico", "brigadista", "comite de seguridad",
        "loto", "bloqueo y etiquetado", "alturas", "ergonom", "guarda en torno",
        "maquinaria", "inspeccion de areas", "higiene industrial", "5s",
    ),
    "integral": (
        "politica integrada", "politica del sistema", "sistema integrado de gestion", "sig",
        "alcance del sistema integrado", "revision por la direccion", "comite de la direccion",
        "estructura organizacional", "asignacion de responsabilidades",
        "planificacion", "comunicacion interna", "participacion de los trabajadores",
        "cuestiones internas", "cuestiones externas", "plan anual de auditorias",
        "plan de auditoria integral", "informe de auditoria interna del sig",
        "informe de auditoria integral", "objetivos estrategicos",
    ),
}

# Documentos que son transversales al SIG por definición.
TRANSVERSALES = (
    "manual del sistema integrado", "politica integrada", "politica del sistema integrado",
    "alcance del sistema integrado", "organigrama", "mapa de procesos",
    "revision por la direccion", "revision por la gerencia",
    "acta de nombramiento del responsable del sig", "objetivos del sistema integrado",
    "objetivos estrategicos y metas", "plan anual de auditorias",
    "plan de auditoria interna", "informe de auditoria interna",
    "cuadro de mando integral", "listado maestro de informacion documentada",
)


def clasificar_ambitos(nombre: str, texto_muestra: str = "") -> tuple[list[str], str]:
    """Devuelve (ámbitos, ámbito principal) para un documento.

    Se apoya en el nombre del archivo, las referencias normativas explícitas
    del encabezado documental (ISO 9001/14001/45001) y el contenido del texto.
    """
    n = normalizar(nombre)
    m = normalizar(texto_muestra[:4000])

    puntajes: dict[str, int] = {k: 0 for k in KEYWORDS}
    for ambito, palabras in KEYWORDS.items():
        for palabra in palabras:
            if palabra in n:
                puntajes[ambito] += 3          # el nombre pesa más
            elif palabra in m:
                puntajes[ambito] += 1

    # Señal fuerte de encabezado normativo (evitando la línea genérica del SIG).
    m_ref = re.search(
        r"(?:referencia normativa aplicable|norma(?:s)? aplicable(?:s)?|ambito del sig)[^\n]{0,120}",
        m,
    )
    if m_ref:
        linea_ref = m_ref.group(0)
        normas_ref = []
        if "9001" in linea_ref:
            puntajes["calidad"] += 6
            normas_ref.append("calidad")
        if "14001" in linea_ref:
            puntajes["ambiente"] += 6
            normas_ref.append("ambiente")
        if "45001" in linea_ref:
            puntajes["seguridad"] += 6
            normas_ref.append("seguridad")
        if len(normas_ref) >= 2:
            puntajes["integral"] += 4

    for marca in TRANSVERSALES:
        if marca in n or marca in m[:1200]:
            puntajes["integral"] += 4
            break

    if all(v == 0 for v in puntajes.values()):
        return ["integral"], "integral"

    ambitos = [a for a, v in puntajes.items() if v > 0]
    # Un documento transversal también sirve a los ámbitos que sí marcó.
    if "integral" in ambitos:
        for a in ("calidad", "ambiente", "seguridad"):
            if puntajes[a] > 0:
                ambitos.append(a)
    principal = max(puntajes.items(), key=lambda kv: kv[1])[0]
    if principal == "integral" and len(ambitos) > 1:
        # Si sólo se marcó transversal por el nombre, el principal es el de mayor puntaje real.
        reales = {a: v for a, v in puntajes.items() if a != "integral" and v > 0}
        if reales:
            principal = max(reales.items(), key=lambda kv: kv[1])[0]
    return sorted(set(ambitos)), principal


# Palabras que sugieren el tipo documental (usado como metadato y en la UI).
TIPO_DOC_PATRONES: list[tuple[str, tuple[str, ...]]] = [
    ("manual", ("manual del sistema", "manual de calidad")),
    ("politica", ("declaracion de la politica", "politica del sistema", "politica integrada", "politica")),
    ("matriz", ("matriz iper", "matriz de aspectos", "matriz de objetivos", "matriz de requisitos", "matriz")),
    ("procedimiento", ("procedimiento",)),
    ("instructivo", ("instructivo",)),
    ("acta", ("acta", "minuta de reunion", "simulacro anual de evacuacion", "revision por la direccion")),
    (
        "informe",
        (
            "informe",
            "reporte de",
            "encuesta de satisfaccion",
            "consolidado de calificaciones",
            "evaluacion semestral de desempeno",
            "objetivos, criterios, alcance y datos generales de la auditoria",
            "condiciones ergonomicas",
        ),
    ),
    ("plan", ("plan maestro", "plan anual", "plan de", "programa de", "programa 5s", "respuesta planificada")),
    ("lista", ("listado", "lista de", "lista maestro", "registro de calibracion", "registro de capacitacion")),
    (
        "formato",
        (
            "formato",
            "bitacora",
            "planilla de control",
            "registro de lecturas",
            "registro de mantenimiento",
            "no conformidad (sac-",
            "reporte de evento",
            "registro de",
        ),
    ),
    ("requisitos", ("requisitos legales", "requisitos y expectativas")),
    ("documento", ("ficha de datos de seguridad", "msds")),
]


def inferir_tipo_documento(nombre: str, texto_muestra: str = "") -> str:
    """Infiere el tipo documental a partir del nombre y del encabezado del contenido."""
    n = normalizar(nombre)
    for tipo, patrones in TIPO_DOC_PATRONES:
        if any(p in n for p in patrones):
            return tipo
    if n.startswith("doc-proc-"):
        return "procedimiento"
    if texto_muestra:
        # Se revisan los primeros ~900 caracteres excluyendo frases genéricas del marco de control.
        cabecera = normalizar(texto_muestra[:900])
        for ruido in (
            "control de informacion documentada",
            "documento controlado",
            "campo de control documental",
            "politica de uso interno",
        ):
            cabecera = cabecera.replace(ruido, " ")
        # En cabecera de contenido, patrones específicos primero (evitando "politica" suelta).
        patrones_contenido: list[tuple[str, tuple[str, ...]]] = [
            ("manual", ("manual de calidad", "manual del sistema")),
            ("politica", ("declaracion de la politica", "politica del sistema", "politica integrada")),
            ("matriz", ("matriz iper", "matriz de aspectos", "matriz de objetivos", "matriz de requisitos", "matriz")),
            (
                "informe",
                (
                    "objetivos, criterios, alcance y datos generales de la auditoria",
                    "evaluacion semestral de desempeno",
                    "encuesta de satisfaccion",
                    "consolidado de calificaciones",
                    "condiciones ergonomicas",
                    "informe",
                ),
            ),
            (
                "plan",
                (
                    "plan maestro",
                    "plan anual",
                    "programa de auditorias",
                    "programa anual de auditorias",
                    "programa 5s",
                    "programa de orden",
                    "respuesta planificada",
                    "situaciones potenciales de emergencia",
                ),
            ),
            ("procedimiento", ("procedimiento",)),
            ("instructivo", ("instructivo",)),
            ("acta", ("minuta de reunion", "simulacro anual de evacuacion", "revision por la direccion", "acta")),
            (
                "formato",
                (
                    "bitacora",
                    "planilla de control",
                    "registro de lecturas",
                    "mantenimiento preventivo",
                    "no conformidad (sac-",
                    "reporte de evento",
                    "formato",
                ),
            ),
            ("lista", ("registro de calibracion", "registro de capacitacion", "listado", " lista de")),
            ("formato", ("registro de",)),
            ("requisitos", ("requisitos legales", "requisitos y expectativas")),
            ("documento", ("ficha de datos de seguridad", "msds")),
        ]
        for tipo, patrones in patrones_contenido:
            if any(p in cabecera for p in patrones):
                return tipo
    return "documento"


# --------------------------------------------------------------------------- #
# Registro documental
# --------------------------------------------------------------------------- #
def clave_documento(documento: str, ruta: str | Path) -> str:
    """Identificador único de un documento dentro del catálogo.

    Combina el nombre visible con un resumen corto de la ruta, de modo que
    dos archivos homónimos en carpetas distintas sigan siendo distinguibles en
    la matriz de trazabilidad y en las acciones del catálogo:

        ``Documento.docx#a1b2c3``
    """
    resumen = hashlib.sha1(str(ruta).encode("utf-8")).hexdigest()[:6]
    return f"{documento}#{resumen}"


def id_documento(ruta: str | Path) -> str:
    """Identificador corto y seguro para usar en una URL.

    La `clave_documento` es legible pero contiene `#` y espacios, que hay que
    escapar en una URL.  Este identificador (12 hexadecimales) se puede
    escribir tal cual en un endpoint y sigue siendo único dentro del corpus.
    """
    return hashlib.sha1(str(ruta).encode("utf-8")).hexdigest()[:12]


@dataclass
class RegistroEvidencia:
    """Entrada del catálogo documental de evidencias."""

    documento: str
    ruta: str
    tipo: str
    tipo_documento: str
    ambitos: list[str]
    ambito_principal: str
    paginas: int
    bloques: int
    chunks: int
    caracteres: int
    sha256: str
    modificado: str
    indexado: str
    estado: str = "indexado"
    notas: list[str] = field(default_factory=list)
    organizacion: str = ""
    codigo: str = ""
    clave: str = ""
    id: str = ""

    def __post_init__(self) -> None:
        if not self.clave:
            self.clave = clave_documento(self.documento, self.ruta)
        if not self.id:
            self.id = id_documento(self.ruta)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "clave": self.clave,
            "documento": self.documento,
            "ruta": self.ruta,
            "tipo": self.tipo,
            "tipo_documento": self.tipo_documento,
            "ambitos": self.ambitos,
            "ambito_principal": self.ambito_principal,
            "paginas": self.paginas,
            "bloques": self.bloques,
            "chunks": self.chunks,
            "caracteres": self.caracteres,
            "sha256": self.sha256,
            "modificado": self.modificado,
            "indexado": self.indexado,
            "estado": self.estado,
            "notas": self.notas,
            "organizacion": self.organizacion,
            "codigo": self.codigo,
        }


def sha256_archivo(ruta: Path, bloques: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as fh:
        while True:
            bloque = fh.read(bloques)
            if not bloque:
                break
            h.update(bloque)
    return h.hexdigest()


def metadatos_responsable(nombre: str, texto_muestra: str = "") -> dict[str, str]:
    """Extrae metadatos de gestión del nombre del archivo o su encabezado."""
    base = Path(nombre).stem
    sufijo = None
    if "_" in base:
        posible = base.rsplit("_", 1)[-1].strip()
        if 2 <= len(posible) <= 40:
            sufijo = posible
    if not sufijo and texto_muestra:
        m = normalizar(texto_muestra[:1200])
        if "industrias polimericas miranda" in m or "(ipm)" in m:
            sufijo = "Industrias Poliméricas Miranda, C.A. (IPM)"
    return {
        "codigo": re.sub(r"[^A-Za-z0-9]+", "-", base).strip("-"),
        "organizacion": sufijo or "",
        "nombre": truncar(base, 120),
    }


def ahora_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
