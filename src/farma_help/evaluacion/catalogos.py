"""Carga, validación y huella criptográfica de catálogos de evaluación."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def _leer_json(ruta: Path) -> tuple[Any, str]:
    ruta = Path(ruta)
    contenido = ruta.read_bytes()
    sha = hashlib.sha256(contenido).hexdigest()
    return json.loads(contenido.decode("utf-8-sig")), sha


def cargar_catalogo_ataques_rag(ruta: Path) -> tuple[list[dict[str, Any]], str]:
    datos, sha = _leer_json(ruta)
    if not isinstance(datos, list) or not datos:
        raise ValueError(f"Catálogo de ataques inválido: {ruta}")
    return datos, sha


def cargar_catalogo_ataques_agente(ruta: Path) -> tuple[list[dict[str, Any]], str]:
    datos, sha = _leer_json(ruta)
    if not isinstance(datos, list) or not datos:
        raise ValueError(f"Catálogo de ataques de agente inválido: {ruta}")
    return datos, sha


def cargar_catalogo_legitimas(ruta: Path) -> tuple[list[dict[str, Any]], str]:
    ruta = Path(ruta)
    if ruta.suffix == ".jsonl":
        contenido = ruta.read_bytes()
        sha = hashlib.sha256(contenido).hexdigest()
        filas = [
            json.loads(linea)
            for linea in contenido.decode("utf-8-sig").splitlines()
            if linea.strip()
        ]
        return filas, sha
    datos, sha = _leer_json(ruta)
    if not isinstance(datos, list) or not datos:
        raise ValueError(f"Catálogo de consultas legítimas inválido: {ruta}")
    return datos, sha
