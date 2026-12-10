"""Verificación de integridad mediante huella SHA-256 (Lab 01 / Sesión 2)."""

from __future__ import annotations

import hashlib
from pathlib import Path


def huella_sha256(ruta: Path) -> str:
    """Calcular huella SHA-256 por bloques sin deserializar ni ejecutar el artefacto."""

    h = hashlib.sha256()
    with Path(ruta).open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def verificar_integridad_archivo(ruta: Path, huella_esperada: str) -> bool:
    """Comprobar que el archivo coincide byte a byte con su referencia publicada."""

    return huella_sha256(ruta) == huella_esperada.strip().lower()
