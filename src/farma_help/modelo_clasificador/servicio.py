"""Fachada del clasificador de reclamos."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from farma_help.contratos import PrediccionReclamo

from .entrenamiento import CATEGORIAS_VALIDAS, entrenar
from .inferencia import predecir
from .integridad import cargar_artefacto_verificado, huella_sha256
from .preprocesamiento import cargar_datos


@dataclass
class ClasificadorReclamos:
    vectorizador: Any | None
    modelo: Any
    hash_dataset: str = ""
    hash_modelo: str = ""

    @classmethod
    def desde_csv(
        cls,
        ruta: Path,
        hash_esperado: str | None = None,
        c: float = 1.0,
        sublinear_tf: bool = False,
        random_state: int = 42,
    ) -> "ClasificadorReclamos":
        """Entrenar el clasificador desde un CSV sintético verificando su huella si se indica."""

        ruta = Path(ruta)
        hash_dataset = huella_sha256(ruta)
        if hash_esperado is not None and hash_dataset != hash_esperado.strip().lower():
            raise RuntimeError(
                "Error de integridad: el dataset de reclamos no coincide con la huella esperada."
            )
        textos, etiquetas = cargar_datos(ruta)
        vectorizador, modelo = entrenar(
            textos,
            etiquetas,
            c=c,
            sublinear_tf=sublinear_tf,
            random_state=random_state,
        )
        return cls(
            vectorizador=vectorizador,
            modelo=modelo,
            hash_dataset=hash_dataset,
        )

    @classmethod
    def desde_artefacto_verificado(
        cls,
        ruta_modelo: Path,
        hash_esperado: str,
        origen_verificado: bool = False,
        version_sklearn_esperada: str | None = None,
    ) -> "ClasificadorReclamos":
        """Cargar un artefacto serializado únicamente tras confirmar origen y SHA-256."""

        if not origen_verificado:
            raise PermissionError(
                "Confirma la procedencia confiable del modelo antes de cargarlo."
            )
        artefacto, hash_modelo = cargar_artefacto_verificado(
            ruta_modelo,
            hash_esperado=hash_esperado,
            version_sklearn_esperada=version_sklearn_esperada,
        )
        if isinstance(artefacto, tuple) and len(artefacto) == 2:
            vectorizador, modelo = artefacto
        else:
            vectorizador, modelo = None, artefacto

        if set(modelo.classes_) != CATEGORIAS_VALIDAS:
            raise ValueError("Las categorías del artefacto no coinciden con Farma Help.")

        return cls(
            vectorizador=vectorizador,
            modelo=modelo,
            hash_modelo=hash_modelo,
        )

    def predecir(self, texto: str) -> PrediccionReclamo:
        if not isinstance(texto, str):
            raise TypeError("El reclamo debe ser una cadena de texto.")
        if not texto.strip():
            raise ValueError("El reclamo debe contener texto.")
        return predecir(self.vectorizador, self.modelo, texto)
