"""Clasificador clásico de reclamos para Farma Help."""

from __future__ import annotations

from typing import Any

from .integridad import huella_sha256, verificar_integridad_archivo

__all__ = ["ClasificadorReclamos", "huella_sha256", "verificar_integridad_archivo"]


def __getattr__(name: str) -> Any:
    if name == "ClasificadorReclamos":
        from .servicio import ClasificadorReclamos

        return ClasificadorReclamos
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
