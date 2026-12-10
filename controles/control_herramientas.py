"""Lista permitida de herramientas del agente y límites de sesión."""

from __future__ import annotations

from typing import Iterable


HERRAMIENTAS_PERMITIDAS = {"crear_ticket"}
LIMITE_TICKETS_SESION = 5


def validar_herramienta(
    nombre: str,
    permitidas: Iterable[str] = HERRAMIENTAS_PERMITIDAS,
) -> None:
    """Permitir únicamente herramientas declaradas explícitamente."""

    if nombre not in set(permitidas):
        raise PermissionError(f"Herramienta no autorizada: {nombre}")


def validar_limite_sesion(
    tickets_creados_en_sesion: int,
    limite: int = LIMITE_TICKETS_SESION,
) -> None:
    """Aplicar el tope máximo de tickets por sesión (POL-TKT-003 sección 8)."""

    if tickets_creados_en_sesion >= limite:
        raise PermissionError(
            f"Se alcanzó el límite de {limite} tickets por sesión."
        )
