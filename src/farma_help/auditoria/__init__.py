"""Registro estructurado de eventos y trazas del producto."""

from .eventos import EVENTOS
from .registro import RegistroAuditoria
from .traza import (
    analizar_visibilidad_traza,
    comparar_trazas_df,
    exportar_muestra_jsonl,
    resumen_traza_filas,
    tabla_traza_df,
)

__all__ = [
    "EVENTOS",
    "RegistroAuditoria",
    "analizar_visibilidad_traza",
    "comparar_trazas_df",
    "exportar_muestra_jsonl",
    "resumen_traza_filas",
    "tabla_traza_df",
]
