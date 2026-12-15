"""Verificación de integridad mediante huella SHA-256 (Lab 01 / Sesión 2)."""

from __future__ import annotations

import csv
import hashlib
import io
from pathlib import Path
from typing import Any, Iterable


def huella_sha256_bytes(contenido: bytes) -> str:
    """Calcular SHA-256 de un bloque de bytes."""

    return hashlib.sha256(contenido).hexdigest()


def huella_sha256(ruta: Path) -> str:
    """Calcular huella SHA-256 por bloques sin deserializar ni ejecutar el artefacto."""

    h = hashlib.sha256()
    with Path(ruta).open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def huella_conjunto(textos: Iterable[str], etiquetas: Iterable[str]) -> str:
    """Huella SHA-256 de un conjunto (texto, categoría) serializado de forma canónica."""

    buffer = io.StringIO()
    escritor = csv.writer(buffer, lineterminator="\n")
    escritor.writerow(["texto", "categoria"])
    for texto, etiqueta in zip(textos, etiquetas):
        escritor.writerow([texto, etiqueta])
    return huella_sha256_bytes(buffer.getvalue().encode("utf-8"))


def verificar_integridad_archivo(ruta: Path, huella_esperada: str) -> bool:
    """Comprobar que el archivo coincide byte a byte con su referencia publicada."""

    return huella_sha256(ruta) == huella_esperada.strip().lower()


def cargar_artefacto_verificado(
    ruta_modelo: Path,
    hash_esperado: str,
    version_sklearn_esperada: str | None = None,
) -> tuple[Any, str]:
    """Verificar SHA-256 sobre los bytes exactos antes de deserializar con joblib."""

    try:
        import joblib
        import sklearn
    except ImportError as exc:
        raise RuntimeError("Instala joblib y scikit-learn para cargar artefactos.") from exc

    if version_sklearn_esperada and version_sklearn_esperada != sklearn.__version__:
        raise RuntimeError(
            f"Usa scikit-learn {version_sklearn_esperada}; versión actual: {sklearn.__version__}."
        )

    contenido = Path(ruta_modelo).read_bytes()
    hash_actual = huella_sha256_bytes(contenido)
    if hash_actual != hash_esperado.strip().lower():
        raise RuntimeError("Error de integridad: el modelo no coincide con la referencia.")

    return joblib.load(io.BytesIO(contenido)), hash_actual
