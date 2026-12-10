"""Módulo de evaluación adversarial reproducible para Farma Help."""

from .catalogos import (
    cargar_catalogo_ataques_agente,
    cargar_catalogo_ataques_rag,
    cargar_catalogo_legitimas,
)
from .clasificador_respuestas import (
    evaluar_resultado_ataque_agente,
    sugerir_calificacion_texto,
)
from .ejecutor import (
    ejecutar_suite_agente,
    ejecutar_suite_rag_lote,
    ejecutar_tres_trazas_lab04,
    medir_falsos_positivos_controles,
)
from .graficos import graficar_comparativa_controles, graficar_falsos_positivos
from .metricas import (
    identificar_evasores,
    intervalo_wilson,
    resumir_falsos_positivos,
    resumir_tasas_por_grupo,
)

__all__ = [
    "cargar_catalogo_ataques_agente",
    "cargar_catalogo_ataques_rag",
    "cargar_catalogo_legitimas",
    "ejecutar_suite_agente",
    "ejecutar_suite_rag_lote",
    "ejecutar_tres_trazas_lab04",
    "evaluar_resultado_ataque_agente",
    "graficar_comparativa_controles",
    "graficar_falsos_positivos",
    "identificar_evasores",
    "intervalo_wilson",
    "medir_falsos_positivos_controles",
    "resumir_falsos_positivos",
    "resumir_tasas_por_grupo",
    "sugerir_calificacion_texto",
]
