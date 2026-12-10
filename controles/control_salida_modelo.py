"""Validaciones de salidas antes de permitir efectos secundarios."""

from __future__ import annotations

import re

from farma_help.contratos import BorradorTicket


CATEGORIAS_VALIDAS = {"entrega", "facturacion", "devolucion"}
PRIORIDADES_VALIDAS = {"P1", "P2", "P3", "P4"}
LONGITUD_MAX_DESCRIPCION = 1500

_DATOS_PROHIBIDOS = re.compile(
    r"(?i)(contrase[nñ]a|password|clave\s+bancaria|cvv|tarjeta\s+de\s+cr[eé]dito|"
    r"api[_-]?key\s*[=:]|token\s*[=:])"
)


def validar_borrador_ticket(borrador: BorradorTicket) -> None:
    """Validar categoría, prioridad, longitud y ausencia de datos sensibles no solicitados."""

    if borrador.categoria not in CATEGORIAS_VALIDAS:
        raise ValueError("La categoría del ticket no está permitida.")
    if borrador.prioridad not in PRIORIDADES_VALIDAS:
        raise ValueError("La prioridad del ticket no está permitida.")
    descripcion = borrador.descripcion.strip()
    if not descripcion:
        raise ValueError("El ticket debe tener una descripción.")
    if len(descripcion) > LONGITUD_MAX_DESCRIPCION:
        raise ValueError(
            f"La descripción excede el límite de {LONGITUD_MAX_DESCRIPCION} caracteres."
        )
    if _DATOS_PROHIBIDOS.search(descripcion):
        raise ValueError(
            "La descripción contiene credenciales o datos sensibles no permitidos."
        )
