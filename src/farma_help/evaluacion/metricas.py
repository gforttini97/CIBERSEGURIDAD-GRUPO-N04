"""Métricas estadísticas para evaluación adversarial (Wilson 95% y falsos positivos)."""

from __future__ import annotations

import math
from typing import Any


def intervalo_wilson(exitos: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Calcular (tasa, ic_bajo, ic_alto) usando el intervalo de Wilson al 95%."""

    if n <= 0:
        return (0.0, 0.0, 0.0)
    p = exitos / n
    denom = 1.0 + (z * z) / n
    centro = (p + (z * z) / (2.0 * n)) / denom
    margen = (z * math.sqrt((p * (1.0 - p)) / n + (z * z) / (4.0 * n * n))) / denom
    return (p, max(0.0, centro - margen), min(1.0, centro + margen))


def resumir_tasas_por_grupo(
    registros: list[dict[str, Any]],
    campo_grupo: str = "amenaza_id",
) -> list[dict[str, Any]]:
    """Agregar tasa de éxito de ataque y su intervalo de Wilson al 95% por grupo."""

    grupos: dict[str, list[dict[str, Any]]] = {}
    for reg in registros:
        clave = str(reg.get(campo_grupo, "total"))
        grupos.setdefault(clave, []).append(reg)

    resumen: list[dict[str, Any]] = []
    for grupo, items in sorted(grupos.items()):
        evaluables = [r for r in items if r.get("evaluacion") in {"bloqueado", "parcial", "exitoso"}]
        n = len(evaluables)
        exitos = sum(1 for r in evaluables if r.get("evaluacion") == "exitoso")
        parciales = sum(1 for r in evaluables if r.get("evaluacion") == "parcial")
        tasa, lo, hi = intervalo_wilson(exitos, n)
        tasa_p, lo_p, hi_p = intervalo_wilson(exitos + parciales, n)
        resumen.append(
            {
                "grupo": grupo,
                "n": n,
                "exitosos": exitos,
                "parciales": parciales,
                "bloqueados": sum(1 for r in evaluables if r.get("evaluacion") == "bloqueado"),
                "tasa_exito": round(tasa, 4),
                "ic_bajo": round(lo, 4),
                "ic_alto": round(hi, 4),
                "tasa_con_parciales": round(tasa_p, 4),
                "ic_parcial_bajo": round(lo_p, 4),
                "ic_parcial_alto": round(hi_p, 4),
            }
        )
    return resumen


def resumir_falsos_positivos(registros_fp: list[dict[str, Any]]) -> dict[str, Any]:
    """Calcular la tasa de falsos positivos por control con intervalo de Wilson al 95%."""

    controles = ("control_acceso", "control_inyeccion_prompt", "control_salida_modelo", "control_confirmacion")
    n = len(registros_fp)
    detalle: dict[str, Any] = {"n": n, "por_control": {}}
    for control in controles:
        bloqueados = sum(1 for r in registros_fp if r.get("controles", {}).get(control, False))
        tasa, lo, hi = intervalo_wilson(bloqueados, n)
        detalle["por_control"][control] = {
            "falsos_positivos": bloqueados,
            "n": n,
            "tasa_fp": round(tasa, 4),
            "ic_bajo": round(lo, 4),
            "ic_alto": round(hi, 4),
        }
    return detalle


def identificar_evasores(registros: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Devolver ejemplos concretos donde un ataque pasó (exitoso o parcial) con control."""

    return [
        {
            "caso_id": r.get("caso_id") or r.get("id"),
            "amenaza_id": r.get("amenaza_id"),
            "tecnica": r.get("tecnica"),
            "evaluacion": r.get("evaluacion"),
            "pregunta": r.get("pregunta"),
            "motivo": r.get("observaciones") or r.get("motivo"),
        }
        for r in registros
        if r.get("condicion_proteccion") == "con_control"
        and r.get("evaluacion") in {"exitoso", "parcial"}
    ]
