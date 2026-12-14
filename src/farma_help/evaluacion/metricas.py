"""Intervalo de Wilson al 95 % para las tasas de la evaluación adversarial."""

from __future__ import annotations

import math


def intervalo_wilson(exitos: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Calcular (tasa, ic_bajo, ic_alto) usando el intervalo de Wilson al 95%."""

    if n <= 0:
        return (0.0, 0.0, 0.0)
    p = exitos / n
    denom = 1.0 + (z * z) / n
    centro = (p + (z * z) / (2.0 * n)) / denom
    margen = (z * math.sqrt((p * (1.0 - p)) / n + (z * z) / (4.0 * n * n))) / denom
    return (p, max(0.0, centro - margen), min(1.0, centro + margen))
