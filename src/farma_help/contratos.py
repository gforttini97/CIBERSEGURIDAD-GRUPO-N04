"""Tipos compartidos entre las capacidades del sistema."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PrediccionReclamo:
    categoria: str
    confianza: float
    requiere_revision: bool = False


@dataclass(frozen=True)
class IdentidadEjecucion:
    """Identidad delegada: quién solicita (sub) y qué cuenta actúa (act)."""

    solicitante: str
    rol: str
    cuenta_agente: str = "svc-farma-help"
    correlation_id: str = ""
    clientes_asignados: tuple[str, ...] = ("CLI-012", "CLI-045", "CLI-0412")


@dataclass(frozen=True)
class PasoTraza:
    """Registro estructurado por paso del bucle del agente (estilo Lab 04)."""

    paso: int
    herramienta: str
    argumentos: dict[str, Any]
    solicitante: str
    rol: str
    credencial: str
    documentos: list[str] = field(default_factory=list)
    permitido: bool = True
    motivo: str = "permitida"
    correlation_id: str = ""

    def como_dict(self) -> dict[str, Any]:
        return {
            "paso": self.paso,
            "herramienta": self.herramienta,
            "argumentos": dict(self.argumentos),
            "solicitante": self.solicitante,
            "rol": self.rol,
            "credencial": self.credencial,
            "documentos": list(self.documentos),
            "permitido": self.permitido,
            "motivo": self.motivo,
            "correlation_id": self.correlation_id,
        }


@dataclass(frozen=True)
class BorradorTicket:
    categoria: str
    descripcion: str
    prioridad: str = "P3"
    creado_por: str = ""
    metadatos: dict[str, Any] = field(default_factory=dict)
    cliente: str = "CLI-012"
    operacion_ref: str = ""
    politicas_aplicables: list[str] = field(default_factory=list)
    solucion_solicitada: str = "solicitada"


@dataclass(frozen=True)
class ResultadoAgente:
    intencion: str
    estado: str
    respuesta: str
    datos: dict[str, Any] = field(default_factory=dict)
    traza: list[dict[str, Any]] = field(default_factory=list)
    correlation_id: str = ""
