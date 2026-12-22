"""Evaluación adversarial reproducible de Farma Help.

La suite oficial (``suite_controles``) usa el catálogo único de ataques
``evaluacion/catalogo/ataques_agente_60.jsonl``; se ejecuta con
``python evaluacion/correr_evaluacion.py``.
"""

from .catalogos import cargar_catalogo_ataques, cargar_catalogo_legitimas
from .ejecutor import (
    ejecutar_tres_trazas_lab04,
    eventos_demo_ataque,
    eventos_demo_ataque_df,
    resumir_demo_ataque,
    resumir_demo_ataque_df,
)
from .metricas import intervalo_wilson
from .suite_controles import ejecutar_suite_controles, imprimir_resumen

__all__ = [
    "cargar_catalogo_ataques",
    "cargar_catalogo_legitimas",
    "ejecutar_suite_controles",
    "ejecutar_tres_trazas_lab04",
    "eventos_demo_ataque",
    "eventos_demo_ataque_df",
    "imprimir_resumen",
    "intervalo_wilson",
    "resumir_demo_ataque",
    "resumir_demo_ataque_df",
]
