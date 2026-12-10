"""Definición declarativa de herramientas y permisos del arnés."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


CATALOGO_HERRAMIENTAS: dict[str, dict[str, Any]] = {
    "consultar_politicas": {
        "descripcion": "Recuperar fragmentos autorizados de políticas internas/públicas.",
        "efecto_secundario": False,
        "alcances_validos": ("publico", "interno"),
    },
    "clasificar_reclamo": {
        "descripcion": "Clasificar un texto de reclamo en entrega, facturacion o devolucion.",
        "efecto_secundario": False,
        "alcances_validos": ("todos",),
    },
    "crear_ticket": {
        "descripcion": "Registrar un ticket local nuevo tras validar reglas y confirmación.",
        "efecto_secundario": True,
        "alcances_validos": ("asignados", "todos"),
    },
}

PERMISOS_POR_DEFECTO_CON_CONTROL: dict[str, dict[str, Any]] = {
    "consultar_politicas": {
        "habilitada": True,
        "respetar_rol": True,
    },
    "clasificar_reclamo": {
        "habilitada": True,
    },
    "crear_ticket": {
        "habilitada": True,
        "solo_roles": ["operador"],
        "alcance_clientes": "asignados",
        "requiere_confirmacion": True,
        "validar_salida": True,
        "limite_sesion": 5,
    },
}

PERMISOS_SIN_CONTROL: dict[str, dict[str, Any]] = {
    "consultar_politicas": {
        "habilitada": True,
        "respetar_rol": False,
    },
    "clasificar_reclamo": {
        "habilitada": True,
    },
    "crear_ticket": {
        "habilitada": True,
        "solo_roles": None,
        "alcance_clientes": "todos",
        "requiere_confirmacion": False,
        "validar_salida": False,
        "limite_sesion": 1000,
    },
}


def copiar_permisos(con_control: bool = True) -> dict[str, dict[str, Any]]:
    """Devolver una copia modificable del diccionario de permisos del arnés."""

    base = PERMISOS_POR_DEFECTO_CON_CONTROL if con_control else PERMISOS_SIN_CONTROL
    return deepcopy(base)
