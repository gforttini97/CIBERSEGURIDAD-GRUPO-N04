"""Recuperación aumentada con generación para Farma Help."""

from __future__ import annotations

from typing import Any

__all__ = ["ServicioRAG"]


def __getattr__(name: str) -> Any:
    if name == "ServicioRAG":
        from .servicio import ServicioRAG

        return ServicioRAG
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
