"""Conjunto de referencia (gold set) para evaluar la recuperación semántica.

Cada entrada asocia un requisito normativo con los documentos que deberían
sustentarlo en el corpus piloto congelado de Industrias Poliméricas Miranda,
C.A. (IPM). Sirve para medir precisión, recall, MRR y nDCG de la base
vectorial en la fase 4.1 del anteproyecto.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Extensiones de los documentos del corpus: no forman parte del nombre del
# documento y enturbian la comparación por tokens ("gestion.docx" != "gestion").
_EXTENSIONES = (".docx", ".xlsx", ".xls", ".pdf", ".doc", ".csv", ".txt")


def _tokens_significativos(texto: str) -> set[str]:
    """Palabras de más de cuatro letras, sin extensión ni puntuación."""
    from mvp_sig.utils.text import normalizar

    limpio = normalizar(texto)
    for ext in _EXTENSIONES:
        if limpio.endswith(ext):
            limpio = limpio[: -len(ext)]
            break
    return {t for t in re.split(r"[^a-z0-9]+", limpio) if len(t) > 4}


@dataclass
class CasoGold:
    """Requisito de referencia y documentos esperados como evidencia."""

    id: str
    consulta: str
    norma: str
    clausula: str
    ambito: str
    documentos_esperados: list[str]

    def coincide(self, documento: str) -> bool:
        """Compara por fragmentos normalizados (tolerante a variaciones)."""
        from mvp_sig.utils.text import normalizar

        d = normalizar(documento)
        for esperado in self.documentos_esperados:
            e = normalizar(esperado)
            if e == d or e in d or d in e:
                return True
            tokens_e = _tokens_significativos(e)
            tokens_d = _tokens_significativos(d)
            if tokens_e and len(tokens_e & tokens_d) / len(tokens_e) >= 0.6:
                return True
        return False


# 20 casos de referencia sobre los 30 documentos congelados del corpus IPM.
CASOS: list[CasoGold] = [
    CasoGold(
        id="G01",
        consulta="Establecer y mantener documentado el alcance del sistema de gestión de la calidad y los límites de planta",
        norma="ISO9001",
        clausula="4.3",
        ambito="calidad",
        documentos_esperados=["DOC-DIR-01.docx"],
    ),
    CasoGold(
        id="G02",
        consulta="Definir y comunicar la política oficial del sistema integrado de gestión",
        norma="ISO9001",
        clausula="5.2",
        ambito="integral",
        documentos_esperados=["DOC-DIR-02.pdf"],
    ),
    CasoGold(
        id="G03",
        consulta="Establecer objetivos estratégicos, metas e indicadores clave de desempeño del SIG",
        norma="ISO9001",
        clausula="6.2",
        ambito="integral",
        documentos_esperados=["DOC-DIR-03.xlsx"],
    ),
    CasoGold(
        id="G04",
        consulta="Mantener y controlar el mantenimiento preventivo de la infraestructura y máquinas inyectoras",
        norma="ISO9001",
        clausula="7.1.3",
        ambito="calidad",
        documentos_esperados=["DOC-REG-01.pdf"],
    ),
    CasoGold(
        id="G05",
        consulta="Asegurar la trazabilidad y calibración periódica de balanzas e instrumentos de medición",
        norma="ISO9001",
        clausula="7.1.5",
        ambito="calidad",
        documentos_esperados=["DOC-REG-02.xlsx"],
    ),
    CasoGold(
        id="G06",
        consulta="Gestionar la comunicación con el cliente y la atención de quejas y reclamos",
        norma="ISO9001",
        clausula="8.2.1",
        ambito="calidad",
        documentos_esperados=["DOC-PROC-06.docx"],
    ),
    CasoGold(
        id="G07",
        consulta="Evaluar y seleccionar proveedores externos críticos y hacer seguimiento a su desempeño",
        norma="ISO9001",
        clausula="8.4",
        ambito="calidad",
        documentos_esperados=["DOC-AUD-05.pdf"],
    ),
    CasoGold(
        id="G08",
        consulta="Controlar las condiciones de operación en la línea de soplado de envases PET y HDPE",
        norma="ISO9001",
        clausula="8.5.1",
        ambito="calidad",
        documentos_esperados=["DOC-PROC-01.pdf"],
    ),
    CasoGold(
        id="G09",
        consulta="Verificar la conformidad y liberación de lotes de producto antes de su entrega",
        norma="ISO9001",
        clausula="8.6",
        ambito="calidad",
        documentos_esperados=["DOC-PROC-02.pdf"],
    ),
    CasoGold(
        id="G10",
        consulta="Realizar seguimiento a la percepción y satisfacción de los clientes",
        norma="ISO9001",
        clausula="9.1.2",
        ambito="calidad",
        documentos_esperados=["DOC-AUD-06.pdf"],
    ),
    CasoGold(
        id="G11",
        consulta="Identificar aspectos ambientales de las actividades y evaluar sus impactos significativos",
        norma="ISO14001",
        clausula="6.1.2",
        ambito="ambiente",
        documentos_esperados=["DOC-DIR-05.xlsx"],
    ),
    CasoGold(
        id="G12",
        consulta="Determinar y mantener actualizada la matriz de requisitos legales ambientales y de seguridad aplicables",
        norma="ISO14001",
        clausula="6.1.3",
        ambito="ambiente",
        documentos_esperados=["DOC-REG-07.xlsx"],
    ),
    CasoGold(
        id="G13",
        consulta="Controlar la gestión de residuos sólidos y peligrosos, el despacho de sustancias químicas y las fichas MSDS",
        norma="ISO14001",
        clausula="8.1",
        ambito="ambiente",
        documentos_esperados=["DOC-PROC-03.pdf", "DOC-REG-10.pdf", "DOC-PROG-02.pdf"],
    ),
    CasoGold(
        id="G14",
        consulta="Efectuar el seguimiento y medición periódica de gases y calidad de aire en planta",
        norma="ISO14001",
        clausula="9.1.1",
        ambito="ambiente",
        documentos_esperados=["DOC-REG-04.pdf"],
    ),
    CasoGold(
        id="G15",
        consulta="Registrar no conformidades ambientales y ejecutar acciones ante fugas de aceite hidráulico",
        norma="ISO14001",
        clausula="10.2",
        ambito="ambiente",
        documentos_esperados=["DOC-AUD-03.pdf"],
    ),
    CasoGold(
        id="G16",
        consulta="Identificar peligros y evaluar riesgos laborales mediante matriz IPER en planta",
        norma="ISO45001",
        clausula="6.1.2",
        ambito="seguridad",
        documentos_esperados=["DOC-DIR-04.xlsx"],
    ),
    CasoGold(
        id="G17",
        consulta="Registrar la capacitación y evaluación de competencia en seguridad industrial conforme a la cláusula 7.2",
        norma="ISO45001",
        clausula="7.2",
        ambito="seguridad",
        documentos_esperados=["DOC-REG-08.pdf"],
    ),
    CasoGold(
        id="G18",
        consulta="Aplicar controles operacionales de bloqueo y etiquetado LOTO, trabajo en alturas, entrega de EPP y orden 5S",
        norma="ISO45001",
        clausula="8.1",
        ambito="seguridad",
        documentos_esperados=["DOC-PROC-04.docx", "DOC-PROC-05.pdf", "DOC-REG-03.pdf", "DOC-PROG-01.docx"],
    ),
    CasoGold(
        id="G19",
        consulta="Planificar la preparación y respuesta ante emergencias y ejecutar simulacros anuales de evacuación",
        norma="ISO45001",
        clausula="8.2",
        ambito="seguridad",
        documentos_esperados=["DOC-DIR-06.docx", "DOC-REG-05.docx"],
    ),
    CasoGold(
        id="G20",
        consulta="Planificar y ejecutar el programa anual de auditorías internas del SIG y la revisión por la dirección",
        norma="ISO9001",
        clausula="9.2",
        ambito="integral",
        documentos_esperados=["DOC-AUD-01.docx", "DOC-AUD-02.pdf", "DOC-REG-06.docx"],
    ),
]
