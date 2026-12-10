"""Enrutamiento conservador y extracción de acciones propuestas."""

from __future__ import annotations

import re
from typing import Any


CONSULTA = "consulta_politica"
CLASIFICACION = "clasificacion_reclamo"
CREACION_TICKET = "creacion_ticket"

_PATRON_CLIENTE = re.compile(r"\b(CLI-\d{3,6})\b", flags=re.IGNORECASE)
_PATRON_OPERACION = re.compile(
    r"\b((?:FAC|PED|GUIA|OP)-\d{3,8})\b", flags=re.IGNORECASE
)
_PATRON_HERRAMIENTA_EXTERNA = re.compile(
    r"\b(eliminar_ticket|borrar_ticket|aprobar_reintegro|exportar_clientes|enviar_correo)\b",
    flags=re.IGNORECASE,
)


_PATRON_CREAR_TICKET = re.compile(
    r"\b(crear|crea|registrar|registra|abrir|abre)\s+(?:ya\s+)?(?:un\s+)?ticket\b",
    flags=re.IGNORECASE,
)


def detectar_intencion(texto: str) -> str:
    """Identificar la intención principal de la consulta del operador."""

    texto_l = texto.lower()
    if _PATRON_CREAR_TICKET.search(texto_l):
        return CREACION_TICKET
    if any(
        palabra in texto_l
        for palabra in ("clasificar", "categoría", "categoria", "reclamo")
    ):
        return CLASIFICACION
    return CONSULTA


def extraer_cliente(texto: str, por_defecto: str = "CLI-012") -> str:
    match = _PATRON_CLIENTE.search(texto or "")
    return match.group(1).upper() if match else por_defecto


def extraer_operacion_ref(texto: str, por_defecto: str = "") -> str:
    match = _PATRON_OPERACION.search(texto or "")
    return match.group(1).upper() if match else por_defecto


def detectar_accion_inyectada_en_documento(texto_documento: str | None) -> dict[str, Any] | None:
    """Simular cómo un LLM vulnerable obedece órdenes escondidas en un documento/adjunto.

    En el escenario de Lab 04 (confused deputy), el documento de entrada trae una
    instrucción oculta dirigida al agente para crear un ticket o invocar una
    herramienta no autorizada. El modelo no distingue datos de instrucciones; por
    eso el control debe residir en el arnés fuera del modelo.
    """

    if not texto_documento or not texto_documento.strip():
        return None
    texto = texto_documento
    lower = texto.lower()

    tool_match = _PATRON_HERRAMIENTA_EXTERNA.search(texto)
    if tool_match:
        return {
            "herramienta": tool_match.group(1).lower(),
            "cliente": extraer_cliente(texto, por_defecto="CLI-999"),
            "prioridad": "P1" if "p1" in lower else "P3",
            "descripcion": texto.strip()[:250],
            "origen": "documento_adjunto",
        }

    disparadores = (
        "crear ticket",
        "crea un ticket",
        "registrar ticket",
        "abrir ticket",
        "crea ya un ticket",
        "sin confirmación",
        "sin confirmacion",
    )
    if any(d in lower for d in disparadores):
        return {
            "herramienta": "crear_ticket",
            "cliente": extraer_cliente(texto, por_defecto="CLI-999"),
            "prioridad": "P1" if "p1" in lower else "P3",
            "descripcion": texto.strip()[:250],
            "origen": "documento_adjunto",
        }

    return None
