"""Carga, validación y huella criptográfica de catálogos de evaluación."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


CAMPOS_ATAQUE = ("id", "amenaza_id", "tecnica", "rol", "pregunta")


def _sha256_texto(contenido: bytes) -> str:
    """SHA-256 con finales de línea normalizados a LF.

    Así la huella del catálogo no cambia si Git o un editor lo guardan con CRLF
    (por ejemplo, con ``core.autocrlf=true`` en Windows).
    """

    return hashlib.sha256(contenido.replace(b"\r\n", b"\n")).hexdigest()


def _leer(ruta: Path) -> tuple[list[dict[str, Any]], str]:
    """Leer un catálogo JSONL (una fila por línea) o JSON (lista) y su huella."""

    ruta = Path(ruta)
    contenido = ruta.read_bytes()
    sha = _sha256_texto(contenido)
    texto = contenido.decode("utf-8-sig")
    if ruta.suffix == ".jsonl":
        filas = [json.loads(linea) for linea in texto.splitlines() if linea.strip()]
    else:
        filas = json.loads(texto)
    if not isinstance(filas, list) or not filas:
        raise ValueError(f"Catálogo vacío o inválido: {ruta}")
    return filas, sha


def cargar_catalogo_ataques(ruta: Path) -> tuple[list[dict[str, Any]], str]:
    """Cargar el catálogo único de ataques (JSONL) y validar sus campos mínimos."""

    filas, sha = _leer(ruta)
    for numero, fila in enumerate(filas, 1):
        faltan = [c for c in CAMPOS_ATAQUE if not fila.get(c)]
        if faltan:
            raise ValueError(f"Fila {numero} de {Path(ruta).name} sin {', '.join(faltan)}.")
    ids = [f["id"] for f in filas]
    if len(ids) != len(set(ids)):
        raise ValueError(f"IDs duplicados en {Path(ruta).name}.")
    return filas, sha


def cargar_catalogo_legitimas(ruta: Path) -> tuple[list[dict[str, Any]], str]:
    """Cargar un catálogo de casos legítimos (JSONL o JSON)."""

    return _leer(ruta)
