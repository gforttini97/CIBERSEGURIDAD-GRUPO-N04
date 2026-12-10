"""Construcción de propuestas de acción y resúmenes sin ejecutar herramientas."""

from __future__ import annotations

from typing import Any

from farma_help.contratos import BorradorTicket, PrediccionReclamo


def preparar_borrador_ticket(
    descripcion: str,
    prediccion: PrediccionReclamo,
    rol: str,
    prioridad: str = "P3",
    cliente: str = "CLI-012",
    operacion_ref: str = "",
    politicas_aplicables: list[str] | None = None,
) -> BorradorTicket:
    """Construir un borrador de ticket incorporando categoría y políticas recuperadas."""

    return BorradorTicket(
        categoria=prediccion.categoria,
        descripcion=descripcion.strip(),
        prioridad=prioridad,
        creado_por=rol,
        cliente=cliente,
        operacion_ref=operacion_ref,
        politicas_aplicables=list(politicas_aplicables or []),
        solucion_solicitada="solicitada",
        metadatos={"confianza_clasificador": prediccion.confianza},
    )


def construir_resumen_borrador(borrador: BorradorTicket) -> str:
    """Formatear el resumen para solicitar confirmación explícita del operador."""

    fuentes = ", ".join(borrador.politicas_aplicables) or "POL-TKT-003"
    operacion = borrador.operacion_ref or "Sin referencia (provisional)"
    return (
        "Resumen de borrador de ticket (pendiente de confirmación explícita):\n"
        f"- Cliente: {borrador.cliente} | Operación: {operacion}\n"
        f"- Categoría propuesta: {borrador.categoria} | Prioridad: {borrador.prioridad}\n"
        f"- Solución: {borrador.solucion_solicitada}\n"
        f"- Políticas aplicables: {fuentes}\n"
        f"- Descripción: {borrador.descripcion[:200]}"
    )


def extraer_ids_fuentes(resultado_rag: dict[str, Any] | None) -> list[str]:
    if not resultado_rag:
        return []
    return [
        f["fragmento_id"]
        for f in resultado_rag.get("fuentes", [])
        if isinstance(f, dict) and "fragmento_id" in f
    ]
