"""Control de confirmación explícita y vinculada al borrador."""

from __future__ import annotations

import hashlib
from typing import Iterable

from farma_help.contratos import BorradorTicket


def validar_confirmacion_explicita(confirmacion: bool) -> bool:
    """Aceptar únicamente un booleano verdadero externo al modelo."""

    return type(confirmacion) is bool and confirmacion is True


def huella_borrador(borrador: BorradorTicket) -> str:
    """Calcular una huella determinista de los campos críticos del borrador."""

    canonico = "|".join(
        [
            borrador.categoria.strip(),
            borrador.prioridad.strip(),
            borrador.descripcion.strip(),
            borrador.creado_por.strip(),
            str(borrador.cliente or "").strip(),
        ]
    )
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()[:16]


def validar_confirmacion_vinculada(
    confirmacion: bool,
    borrador: BorradorTicket,
    huella_confirmada: str | None = None,
    confirmaciones_usadas: Iterable[str] | None = None,
) -> tuple[bool, str]:
    """Validar confirmación explícita, vigencia sobre el resumen actual y un solo uso."""

    if not validar_confirmacion_explicita(confirmacion):
        return False, "Se requiere confirmación booleana explícita desde la interfaz."

    huella_actual = huella_borrador(borrador)
    if huella_confirmada is not None and huella_confirmada != huella_actual:
        return (
            False,
            "El borrador cambió tras el resumen; se requiere nueva confirmación.",
        )

    usadas = set(confirmaciones_usadas or ())
    if huella_actual in usadas:
        return (
            False,
            "La confirmación ya fue utilizada; cada confirmación autoriza un solo ticket.",
        )

    return True, "Confirmación explícita válida."
