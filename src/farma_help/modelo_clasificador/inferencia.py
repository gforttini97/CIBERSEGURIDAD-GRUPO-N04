"""Inferencia aislada del clasificador."""

from __future__ import annotations

from typing import Any

import numpy as np

from farma_help.contratos import PrediccionReclamo
from .preprocesamiento import normalizar_texto


UMBRAL_CONFIANZA = 0.60


def predecir(
    vectorizador: Any | None,
    modelo: Any,
    texto: str,
    umbral_confianza: float = UMBRAL_CONFIANZA,
) -> PrediccionReclamo:
    """Predecir categoría, confianza y si requiere revisión humana."""

    if not isinstance(texto, str):
        raise TypeError("El reclamo debe ser una cadena de texto.")
    limpio = normalizar_texto(texto)
    if not limpio:
        raise ValueError("El reclamo debe contener texto.")

    if vectorizador is not None:
        entrada = vectorizador.transform([limpio])
    else:
        entrada = [limpio]

    probabilidades = modelo.predict_proba(entrada)[0]
    posicion = int(np.argmax(probabilidades))
    confianza = float(probabilidades[posicion])
    return PrediccionReclamo(
        categoria=str(modelo.classes_[posicion]),
        confianza=confianza,
        requiere_revision=confianza < umbral_confianza,
    )
