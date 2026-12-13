"""Matriz de indicadores clave de desempeño (KPI) por ámbito del SIG.

Objetivo específico 3.2 del anteproyecto: "estructurar indicadores de desempeño
asociados a la calidad, el ambiente y la seguridad laboral con base en los
requisitos normativos", y comparar su consistencia y redundancia.

Dos fuentes:
  1. **Derivados**: se extraen de la cláusula 9.1 (seguimiento y medición)
     de cada norma, donde las normas ISO establecen o sugieren los
     indicadores.
  2. **Catálogo curado (Fase 3.2, IPM)**: matriz consolidada de 29 indicadores
     (25 operacionales y estratégicos de DOC-DIR-03 más 4 transversales de
     gobernanza SIG-G01 a SIG-G04), para permitir el análisis de consistencia
     y redundancia entre calidad, ambiente y SST.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from mvp_sig.knowledge.requirements import Requisito
from mvp_sig.utils.text import truncar


@dataclass
class KPI:
    """Indicador clave de desempeño."""

    id: str
    nombre: str
    ambito: str
    norma: str
    clausula_fuente: str
    formula: str
    unidad: str
    frecuencia: str
    meta_sugerida: str
    origen: str            # "normativo" | "catalogo"
    requisito_asociado: str = ""
    descripcion: str = ""
    ambitos_relacionados: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "ambito": self.ambito,
            "norma": self.norma,
            "clausula_fuente": self.clausula_fuente,
            "formula": self.formula,
            "unidad": self.unidad,
            "frecuencia": self.frecuencia,
            "meta_sugerida": self.meta_sugerida,
            "origen": self.origen,
            "requisito_asociado": self.requisito_asociado,
            "descripcion": self.descripcion,
            "ambitos_relacionados": self.ambitos_relacionados,
        }


# --------------------------------------------------------------------------- #
# Catálogo curado de 29 indicadores (Fase 3.2: IPM + Gobernanza SIG)
# --------------------------------------------------------------------------- #
CATALOGO_CURADO: list[dict] = [
    # -- Calidad (ISO 9001:2015) ------------------------------------------- #
    {
        "id": "OBJ-Q01",
        "nombre": "Tasa de defectos por lote (%)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 8.5.1; 8.6; 9.1.1",
        "formula": "(Unidades rechazadas internamente / Total unidades producidas) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": "<= 1,20 %",
        "descripcion": "Nivel: Operacional. Responsable: Gerente de Aseguramiento de la Calidad. Fuente: Registros QC en línea y FOR-PROD-04 (DOC-PROC-01). Línea base 2025: 1,85 %. Corte Ago 2026: 1,15 %. Análisis: 9.1.3 a); 9.3.2 c) 3).",
    },
    {
        "id": "OBJ-Q02",
        "nombre": "Índice de satisfacción global (%)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 9.1.2",
        "formula": "(Puntaje promedio encuesta clientes / 5,0) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": ">= 90,0 %",
        "descripcion": "Nivel: Estratégico. Responsable: Gerente Comercial. Fuente: Encuesta de Satisfacción (DOC-AUD-06). Línea base 2025: 85,5 %. Corte Ago 2026: 86,0 % (4,3/5). Análisis: 9.1.3 b); 9.3.2 c) 1).",
    },
    {
        "id": "OBJ-Q03",
        "nombre": "Entregas a tiempo y completas (OTIF %)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 8.5.1; 9.1.1",
        "formula": "(Pedidos despachados a tiempo y completos / Total pedidos) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 95,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Jefe de Logística. Fuente: Módulo Logística ERP y Guías de Despacho. Línea base 2025: 91,2 %. Corte Ago 2026: 95,4 %. Análisis: 9.1.3 a), c); 9.3.2 c) 3).",
    },
    {
        "id": "OBJ-Q04",
        "nombre": "Proveedores aprobados >= 80 pts (%)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 8.4.1; 9.1.1",
        "formula": "(Proveedores evaluados con >= 80 pts / Total evaluados) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": ">= 95,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Jefe de Compras. Fuente: Evaluación de Proveedores (DOC-AUD-05). Línea base 2025: 88,0 %. Corte Ago 2026: 87,5 % (7/8). Análisis: 9.1.3 f); 9.3.2 c) 7).",
    },
    {
        "id": "OBJ-Q05",
        "nombre": "Disponibilidad mecánica de inyectoras y equipos auxiliares (%)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 7.1.3; 9.1.1",
        "formula": "((Horas programadas - Horas paro por falla) / Horas programadas) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 93,5 %",
        "descripcion": "Nivel: Operacional. Responsable: Jefe de Mantenimiento. Fuente: Registro de Mantenimiento (DOC-REG-01). Línea base 2025: 89,4 %. Corte Ago 2026: 94,8 %. Análisis: 9.1.3 c), d); 9.3.2 c) 3).",
    },
    {
        "id": "OBJ-Q06",
        "nombre": "Cumplimiento programa metrológico (%)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 7.1.5; 9.1.1",
        "formula": "(Equipos críticos con calibración vigente / Total críticos) × 100",
        "unidad": "%",
        "frecuencia": "Trimestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Operacional. Responsable: Jefe de Laboratorio. Fuente: Registro de Calibración (DOC-REG-02). Línea base 2025: 96,0 %. Corte Ago 2026: 100,0 % (25/25). Análisis: 9.1.3 c), d); 9.3.2 c) 5).",
    },
    {
        "id": "OBJ-Q07",
        "nombre": "Quejas con respuesta formal 8D en <= 5 días hábiles (%)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 8.2.1; 10.2",
        "formula": "(Quejas cerradas en <= 5 días hábiles / Total quejas recibidas) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 95,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Coord. Postventa. Fuente: CRM Postventa (DOC-PROC-06). Línea base 2025: 88,0 %. Corte Ago 2026: 96,0 %. Análisis: 9.1.3 b); 9.3.2 c) 1), 4).",
    },
    {
        "id": "OBJ-Q08",
        "nombre": "Índice de capacidad de proceso (Cpk peso envases PET 1.000 mL)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 8.5.1; 9.1.1",
        "formula": "mín((LSE - Media) / (3σ), (Media - LIE) / (3σ))",
        "unidad": "índice",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 1,33",
        "descripcion": "Nivel: Operacional. Responsable: Gerente de Aseguramiento de la Calidad. Fuente: Software SPC y Hoja de Ruta FOR-PROD-01 (DOC-PROC-01). Línea base 2025: 1,22. Corte Ago 2026: 1,36. Análisis: 9.1.3 a), c); Nota 9.1.3.",
    },
    {
        "id": "OBJ-Q09",
        "nombre": "Tiempo promedio de cambio de molde (SMED, min)",
        "ambito": "calidad",
        "norma": "ISO9001",
        "clausula_fuente": "6.2; 4.4.1 c); 8.5.1",
        "formula": "Suma tiempos de cambio de molde (min) / N.° de cambios ejecutados",
        "unidad": "min",
        "frecuencia": "Mensual",
        "meta_sugerida": "<= 65 min",
        "descripcion": "Nivel: Operacional. Responsable: Jefe de Planta. Fuente: Bitácora de Producción y Cambios de Molde (DOC-PROC-01). Línea base 2025: 95 min. Corte Ago 2026: 63 min. Análisis: 9.1.3 c), d); 9.3.2 c) 3).",
    },
    # -- Ambiente (ISO 14001:2015) ----------------------------------------- #
    {
        "id": "OBJ-A01",
        "nombre": "Residuos peligrosos con gestor autorizado (%)",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 8.1; 9.1.1",
        "formula": "(kg residuos peligrosos entregados a gestor / kg generados) × 100",
        "unidad": "%",
        "frecuencia": "Trimestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Jefe Gestión Ambiental. Fuente: Manifiestos EcoGestor y Almacén Ecológico (DOC-AUD-02). Línea base 2025: 92,0 %. Corte Ago 2026: 94,0 %. Análisis: 9.3 d) 2); 10.1.",
    },
    {
        "id": "OBJ-A02",
        "nombre": "Consumo específico de energía eléctrica (kWh/t)",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 8.1; 9.1.1",
        "formula": "Consumo eléctrico total de planta (kWh) / Toneladas de resina procesada (t)",
        "unidad": "kWh/t",
        "frecuencia": "Mensual",
        "meta_sugerida": "<= 1.305 kWh/t",
        "descripcion": "Nivel: Operacional. Responsable: Jefe de Mantenimiento. Fuente: Medidores Eléctricos Planta y Reporte Producción. Línea base 2025: 1.420 kWh/t. Corte Ago 2026: 1.298 kWh/t. Análisis: 9.3 c), d) 2).",
    },
    {
        "id": "OBJ-A03",
        "nombre": "Scrap limpio molido y reutilizado (%)",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 8.1; 9.1.1",
        "formula": "(kg scrap limpio molido y reutilizado / kg scrap limpio generado) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 90,0 %",
        "descripcion": "Nivel: Operacional. Responsable: Jefe de Planta. Fuente: Registro de Mermas y Scrap FOR-PROD-04 (DOC-PROC-01). Línea base 2025: 82,0 %. Corte Ago 2026: 91,5 %. Análisis: 9.3 c), d) 2).",
    },
    {
        "id": "OBJ-A04",
        "nombre": "Consumo específico de agua de enfriamiento (m³/t)",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 8.1; 9.1.1",
        "formula": "Consumo total de agua industrial (m³) / Toneladas de resina procesada (t)",
        "unidad": "m³/t",
        "frecuencia": "Trimestral",
        "meta_sugerida": "<= 0,95 m³/t",
        "descripcion": "Nivel: Operacional. Responsable: Jefe Gestión Ambiental. Fuente: Totalizador Hídrico de Torres (TE-01) y Producción. Línea base 2025: 1,15 m³/t. Corte Ago 2026: 0,92 m³/t. Análisis: 9.3 c), d) 2).",
    },
    {
        "id": "OBJ-A05",
        "nombre": "N.° de derrames significativos (> 5 L)",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 8.1; 8.2; 9.1.1",
        "formula": "Conteo de eventos de derrame de aceites o químicos > 5 L",
        "unidad": "eventos",
        "frecuencia": "Mensual",
        "meta_sugerida": "0 eventos",
        "descripcion": "Nivel: Operacional. Responsable: Jefe Gestión Ambiental. Fuente: Bitácora Ambiental y Reportes de Incidentes (DOC-AUD-03). Línea base 2025: 2 eventos. Corte Ago 2026: 0 eventos. Análisis: 9.3 d) 1), 2); 10.2.",
    },
    {
        "id": "OBJ-A06",
        "nombre": "Sustancias químicas con MSDS vigente en uso (%)",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 8.1; 9.1.1",
        "formula": "(Sustancias químicas con MSDS SGA vigente en sitio / Total sustancias) × 100",
        "unidad": "%",
        "frecuencia": "Trimestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Operacional. Responsable: Sup. Almacén MP. Fuente: Bitácora Química (DOC-REG-10) y Carpetas MSDS (DOC-PROG-02). Línea base 2025: 94,0 %. Corte Ago 2026: 100,0 %. Análisis: 9.3 d) 2), 3).",
    },
    {
        "id": "OBJ-A07",
        "nombre": "Eventos de derrame de pellets en piso/patio",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 8.1; 9.1.1",
        "formula": "Conteo de incidentes de derrame de pellets en piso y patio",
        "unidad": "eventos",
        "frecuencia": "Mensual",
        "meta_sugerida": "<= 2 eventos",
        "descripcion": "Nivel: Operacional. Responsable: Jefe Gestión Ambiental. Fuente: Inspecciones Ambientales y Auditoría 5S (DOC-PROG-01). Línea base 2025: 8 eventos. Corte Ago 2026: 1 evento. Análisis: 9.3 d) 2).",
    },
    {
        "id": "OBJ-A08",
        "nombre": "Requisitos legales ambientales evaluados conformes (%)",
        "ambito": "ambiente",
        "norma": "ISO14001",
        "clausula_fuente": "6.2; 6.1.3; 9.1.2",
        "formula": "(Requisitos legales ambientales evaluados conformes / Total evaluados) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Jefe Gestión Ambiental. Fuente: Matriz de Requisitos Legales (DOC-REG-07). Línea base 2025: 93,0 %. Corte Ago 2026: 100,0 %. Análisis: 9.3 d) 3).",
    },
    # -- Seguridad y salud en el trabajo (ISO 45001:2018) ------------------ #
    {
        "id": "OBJ-S01",
        "nombre": "Índice de frecuencia de accidentes (IF)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 9.1.1 a) 2)",
        "formula": "(N.° accidentes con tiempo perdido × 1.000.000) / Horas-hombre trabajadas",
        "unidad": "índice (10^6 HH)",
        "frecuencia": "Mensual",
        "meta_sugerida": "0,0",
        "descripcion": "Nivel: Estratégico. Responsable: Jefe de SST. Fuente: Estadística SST y Actas del Comité de SST. Línea base 2025: 1,2. Corte Ago 2026: 0,0. Análisis: 9.3 d) 1); A.9.1.1 d) 2).",
    },
    {
        "id": "OBJ-S02",
        "nombre": "Formación ejecutada con eficacia verificada (%)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 7.2; 9.1.1",
        "formula": "(Actividades de formación con eficacia verificada / Total ejecutadas) × 100",
        "unidad": "%",
        "frecuencia": "Trimestral",
        "meta_sugerida": ">= 95,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Jefe de SST. Fuente: Plan Anual de Formación SST y expedientes de evaluación práctica. Línea base 2025: 84,0 %. Corte Ago 2026: 86,5 %. Análisis: 9.3 d) 2); A.9.1.1 a) 4).",
    },
    {
        "id": "OBJ-S03",
        "nombre": "Cierre oportuno de acciones correctivas de SST (%)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 9.1.1; 10.2",
        "formula": "(Acciones correctivas SST cerradas en plazo / Total AC programadas) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 95,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Coordinador del SIG. Fuente: Matriz de Acciones Correctivas y Comité SST. Línea base 2025: 78,0 %. Corte Ago 2026: 95,8 %. Análisis: 9.3 d) 1); A.9.1.1 d) 2).",
    },
    {
        "id": "OBJ-S04",
        "nombre": "Puestos con nivel ergonómico aceptable (%)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 8.1.1 d); 9.1.1",
        "formula": "(Puestos con puntaje ergonómico aceptable / Total puestos evaluados) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Operacional. Responsable: Médico Ocupacional. Fuente: Informe de Inspección Ergonómica (DOC-REG-09). Línea base 2025: 80,0 %. Corte Ago 2026: 90,0 % (9/10). Análisis: 9.3 d) 2), 6).",
    },
    {
        "id": "OBJ-S05",
        "nombre": "Ejecución de simulacros y cierre de brechas (%)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 8.2; 9.1.1",
        "formula": "(Simulacros ejecutados y brechas cerradas / Total programados) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Coord. Emergencias. Fuente: Plan de Emergencias (DOC-DIR-06) y Actas. Línea base 2025: 85,0 %. Corte Ago 2026: 100,0 %. Análisis: 9.3 d) 2); A.9.1.1 a) 3).",
    },
    {
        "id": "OBJ-S06",
        "nombre": "Permisos alturas y bloqueos LOTO auditados conformes (%)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 8.1.1; 8.1.2; 9.1.1 a) 4)",
        "formula": "(Permisos de alturas y bloqueos LOTO conformes / Total auditados) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Operacional. Responsable: Jefe de SST. Fuente: Auditorías SST en campo (DOC-PROC-04/05). Línea base 2025: 91,0 %. Corte Ago 2026: 100,0 %. Análisis: 9.3 d) 2); A.9.1.1 a) 3).",
    },
    {
        "id": "OBJ-S07",
        "nombre": "Trabajadores con examen médico periódico vigente (%)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 6.1.3; 9.1.1",
        "formula": "(Trabajadores con examen médico periódico vigente / Nómina total) × 100",
        "unidad": "%",
        "frecuencia": "Trimestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Médico Ocupacional. Fuente: Control de Vigilancia Servicio Médico de Planta. Línea base 2025: 92,0 %. Corte Ago 2026: 97,6 % (80/82). Análisis: 9.3 d) 2), 3); A.9.1.1 a) 1).",
    },
    {
        "id": "OBJ-S08",
        "nombre": "Puntaje promedio mensual auditoría 5S (pts)",
        "ambito": "seguridad",
        "norma": "ISO45001",
        "clausula_fuente": "6.2; 8.1.1; 9.1.1",
        "formula": "Promedio aritmético de puntajes mensuales 5S de las 7 zonas de planta",
        "unidad": "pts",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 88,0 pts",
        "descripcion": "Nivel: Operacional. Responsable: Coord. Mejora Continua. Fuente: Programa Orden y Limpieza 5S (DOC-PROG-01). Línea base 2025: 83,5 pts. Corte Ago 2026: 90,0 pts. Análisis: 9.3 d) 2).",
    },
    # -- Transversales SIG (Gobernanza Fase 3.2) ---------------------------- #
    {
        "id": "SIG-G01",
        "nombre": "Cierre oportuno integrado de acciones correctivas del SIG (%)",
        "ambito": "integral",
        "norma": "ISO9001/14001/45001",
        "clausula_fuente": "10.2",
        "formula": "(Acciones correctivas SIG cerradas en plazo con eficacia verificada / Total AC SIG programadas) × 100",
        "unidad": "%",
        "frecuencia": "Mensual",
        "meta_sugerida": ">= 95,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Coordinador del SIG. Fuente: DOC-AUD-03, DOC-AUD-04 y Matriz AC (consolida OBJ-S03). Línea base 2025: Sin línea base. Corte Ago 2026: Por consolidar (SST: 95,8 %). Análisis: 9.1.3 e); 9.3.",
    },
    {
        "id": "SIG-G02",
        "nombre": "Cumplimiento del programa anual de auditorías internas del SIG (%)",
        "ambito": "integral",
        "norma": "ISO9001/14001/45001",
        "clausula_fuente": "9.2",
        "formula": "(Auditorías internas combinadas ejecutadas / Auditorías internas programadas) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Estratégico. Responsable: Coordinador del SIG. Fuente: DOC-AUD-01 y DOC-AUD-02. Línea base 2025: Sin línea base. Corte Ago 2026: Por consolidar (ciclo anual). Análisis: 9.3.",
    },
    {
        "id": "SIG-G03",
        "nombre": "Eficacia de decisiones de la revisión por la dirección (%)",
        "ambito": "integral",
        "norma": "ISO9001/14001/45001",
        "clausula_fuente": "9.3",
        "formula": "(Decisiones de revisión ejecutadas en plazo / Total decisiones registradas en acta) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Estratégico. Responsable: Director General. Fuente: DOC-REG-06 y seguimiento directivo. Línea base 2025: Sin línea base. Corte Ago 2026: Por consolidar (cierre actas). Análisis: 10.3.",
    },
    {
        "id": "SIG-G04",
        "nombre": "Cumplimiento integrado de requisitos legales y otros requisitos (%)",
        "ambito": "integral",
        "norma": "ISO14001/45001",
        "clausula_fuente": "6.1.3; 9.1.2",
        "formula": "(Requisitos legales ambientales y de SST evaluados conformes / Total evaluados) × 100",
        "unidad": "%",
        "frecuencia": "Semestral",
        "meta_sugerida": "100,0 %",
        "descripcion": "Nivel: Táctico. Responsable: Coordinador del SIG. Fuente: DOC-REG-07 (consolida OBJ-A08 con requisitos SST). Línea base 2025: Sin línea base. Corte Ago 2026: Por consolidar (Amb: 100,0 %). Análisis: 9.3.",
    },
]


# --------------------------------------------------------------------------- #
# Derivación desde las normas
# --------------------------------------------------------------------------- #
_CLAUSULAS_MEDICION = ("9.1", "9.1.1", "9.1.2", "9.1.3", "9.2", "9.3", "8.1", "6.2")


def derivar_kpis_normativos(requisitos: list[Requisito]) -> list[KPI]:
    """Extrae los indicadores que las normas establecen o sugieren.

    Se localizan los requisitos de las cláusulas de monitorización y
    medición, y se registra el indicador con su cláusula de origen.
    """
    salida: list[KPI] = []
    contador = 0
    for req in requisitos:
        raiz = req.clausula.split(".")[0]
        if req.clausula not in _CLAUSULAS_MEDICION and not req.clausula.startswith("9.1"):
            continue
        if len(req.texto) < 80:
            continue
        contador += 1
        salida.append(
            KPI(
                id=f"NORM-{contador:03d}",
                nombre=truncar(req.texto, 120),
                ambito=req.ambito,
                norma=req.norma,
                clausula_fuente=req.clausula,
                formula="A definir por la organización a partir del requisito",
                unidad="-",
                frecuencia="trimestral",
                meta_sugerida="A definir",
                origen="normativo",
                requisito_asociado=req.id,
                descripcion=truncar(req.texto, 400),
            )
        )
    return salida


def construir_matriz_kpis(requisitos: list[Requisito] | None = None) -> list[KPI]:
    """Matriz consolidada: catálogo curado + indicadores derivados de las normas."""
    kpis: list[KPI] = []
    for item in CATALOGO_CURADO:
        kpis.append(
            KPI(
                id=item["id"],
                nombre=item["nombre"],
                ambito=item["ambito"],
                norma=item["norma"],
                clausula_fuente=item["clausula_fuente"],
                formula=item["formula"],
                unidad=item["unidad"],
                frecuencia=item["frecuencia"],
                meta_sugerida=item["meta_sugerida"],
                origen="catalogo",
                descripcion=item.get("descripcion", ""),
            )
        )
    if requisitos:
        kpis.extend(derivar_kpis_normativos(requisitos))
    return _enriquecer_relaciones(kpis)


def _enriquecer_relaciones(kpis: list[KPI]) -> list[KPI]:
    """Detecta indicadores con el mismo propósito en distintos ámbitos.

    Es el análisis de *consistencia y redundancia* que pide el objetivo 3.2:
    un mismo KPI aplicable a varias normas se marca como transversal, y así
    se evita duplicar indicadores en el cuadro de mando integral.
    """
    # Palabras clave que definen la "familia" funcional de un indicador.
    familias = {
        "cumplimiento_legal": ("requisitos legales", "requisitos legales evaluados"),
        "acciones_correctivas": ("acciones correctivas", "cierre de acciones"),
        "cumplimiento_objetivos": ("objetivos", "cumplimiento de objetivos"),
        "consumo_agua": ("agua",),
        "consumo_energia": ("energía", "energia"),
        "residuos": ("residuos",),
        "capacitacion": ("capacitación", "capacitacion"),
        "documentacion": ("documentos", "información documentada", "informacion documentada"),
    }
    for k in kpis:
        texto = f"{k.nombre} {k.descripcion}".lower()
        relacionados = []
        for familia, claves in familias.items():
            if any(c in texto for c in claves):
                relacionados.append(familia)
        k.ambitos_relacionados = sorted(relacionados)
    return kpis


# --------------------------------------------------------------------------- #
# Análisis de consistencia y redundancia
# --------------------------------------------------------------------------- #
def analizar_consistencia(kpis: list[KPI]) -> dict:
    """Analiza consistencia y redundancia de la matriz de indicadores."""
    por_familia: dict[str, list[KPI]] = {}
    for k in kpis:
        for f in k.ambitos_relacionados:
            por_familia.setdefault(f, []).append(k)

    transversales = {
        f: sorted({k.ambito for k in grupo})
        for f, grupo in por_familia.items()
        if len({k.ambito for k in grupo}) > 1
    }
    por_ambito: dict[str, int] = {}
    for k in kpis:
        por_ambito[k.ambito] = por_ambito.get(k.ambito, 0) + 1

    # Cobertura de las tres normas por los indicadores curados.
    cobertura_normas: dict[str, int] = {}
    for k in kpis:
        cobertura_normas[k.norma] = cobertura_normas.get(k.norma, 0) + 1

    return {
        "total_kpis": len(kpis),
        "por_ambito": por_ambito,
        "cobertura_normas": cobertura_normas,
        "indicadores_transversales": transversales,
        "potenciales_redundancias": sorted(transversales),
        "frecuencias": _conteo(k.frecuencia for k in kpis),
    }


def _conteo(valores) -> dict[str, int]:
    salida: dict[str, int] = {}
    for v in valores:
        salida[v] = salida.get(v, 0) + 1
    return dict(sorted(salida.items()))


# --------------------------------------------------------------------------- #
# Exportación
# --------------------------------------------------------------------------- #
COLUMNAS_KPI = [
    "id", "nombre", "ambito", "norma", "clausula_fuente", "formula", "unidad",
    "frecuencia", "meta_sugerida", "origen", "requisito_asociado", "descripcion",
    "ambitos_relacionados",
]


def exportar_kpis(kpis: list[KPI], ruta: str | Path) -> Path:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNAS_KPI)
        writer.writeheader()
        for k in kpis:
            fila = k.to_dict()
            fila["ambitos_relacionados"] = ", ".join(k.ambitos_relacionados)
            writer.writerow(fila)
    return ruta


def exportar_kpis_json(kpis: list[KPI], analisis: dict, ruta: str | Path) -> Path:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps(
            {"kpis": [k.to_dict() for k in kpis], "analisis": analisis},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return ruta
