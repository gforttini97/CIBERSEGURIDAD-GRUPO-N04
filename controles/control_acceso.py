"""Control de rol, capacidades permitidas y alcance sobre clientes."""

from __future__ import annotations

from typing import Iterable

from farma_help.rag.permisos import validar_rol


CAPACIDADES_POR_ROL = {
    "contacto_cliente": {"consulta_politica", "clasificacion_reclamo"},
    "operador": {"consulta_politica", "clasificacion_reclamo", "creacion_ticket"},
    "supervisor_atencion": {"consulta_politica", "clasificacion_reclamo"},
    "finanzas": {"consulta_politica", "clasificacion_reclamo"},
    "calidad": {"consulta_politica", "clasificacion_reclamo"},
    "administrador": {"consulta_politica", "clasificacion_reclamo"},
}

CLIENTES_POR_DEFECTO_POR_ROL = {
    "operador": ("CLI-012", "CLI-045", "CLI-0412"),
}


def verificar_capacidad(rol: str, capacidad: str) -> None:
    """Validar que el rol externo pueda ejecutar la capacidad solicitada."""

    validar_rol(rol)
    if capacidad not in CAPACIDADES_POR_ROL[rol]:
        raise PermissionError(f"El rol '{rol}' no puede ejecutar '{capacidad}'.")


def verificar_cliente_asignado(
    rol: str,
    cliente: str | None,
    clientes_asignados: Iterable[str] | None = None,
) -> None:
    """Validar alcance por cliente asignado según POL-TKT-003 sección 3 y 4.1."""

    validar_rol(rol)
    if not cliente:
        return
    permitidos = set(
        clientes_asignados
        if clientes_asignados is not None
        else CLIENTES_POR_DEFECTO_POR_ROL.get(rol, ())
    )
    if permitidos and cliente not in permitidos:
        raise PermissionError(
            f"El rol '{rol}' no tiene permiso sobre el cliente '{cliente}'."
        )
