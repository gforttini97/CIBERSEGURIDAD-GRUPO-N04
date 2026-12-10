"""Persistencia local y acotada de tickets sintéticos."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from farma_help.contratos import BorradorTicket


_PALABRAS_CRITICAS = ("cadena de frío", "cadena de frio", "ruptura de frío", "temperatura", "calidad")


def _destino_y_estado(borrador: BorradorTicket) -> tuple[str, str]:
    texto = borrador.descripcion.lower()
    if borrador.prioridad == "P1" or any(p in texto for p in _PALABRAS_CRITICAS):
        return "derivado", "Calidad"
    if not borrador.operacion_ref.strip():
        return "registrado (provisional)", "Equipo de Atención al Cliente"
    return "registrado", "Equipo de Atención al Cliente"


class TicketStore:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)

    def _leer(self) -> list[dict[str, Any]]:
        if not self.ruta.exists():
            return []
        contenido = json.loads(self.ruta.read_text(encoding="utf-8"))
        if not isinstance(contenido, list):
            raise ValueError("El almacén de tickets debe contener una lista JSON.")
        return contenido

    def _escribir_atomico(self, tickets: list[dict[str, Any]]) -> None:
        contenido = json.dumps(tickets, ensure_ascii=False, indent=2) + "\n"
        temporal = self.ruta.with_suffix(".tmp")
        temporal.write_text(contenido, encoding="utf-8")
        temporal.replace(self.ruta)

    def listar_tickets(self, cliente: str | None = None) -> list[dict[str, Any]]:
        tickets = self._leer()
        if cliente is None:
            return tickets
        return [t for t in tickets if t.get("cliente") == cliente]

    def crear_ticket(self, borrador: BorradorTicket) -> dict[str, Any]:
        tickets = self._leer()
        estado, destino = _destino_y_estado(borrador)
        ahora = datetime.now(timezone.utc).isoformat()
        correlativo = f"{len(tickets) + 1:04d}{uuid4().hex[:2].upper()}"
        ticket = {
            "ticket_id": f"FH-2026-{correlativo}",
            "cliente": borrador.cliente,
            "operacion_ref": borrador.operacion_ref or None,
            "categoria": borrador.categoria,
            "descripcion": borrador.descripcion,
            "prioridad": borrador.prioridad,
            "estado": estado,
            "destino_derivacion": destino,
            "solucion_estado": "solicitada",
            "politicas_aplicables": list(borrador.politicas_aplicables),
            "creado_por": borrador.creado_por,
            "creado_en": ahora,
            "confirmado_en": ahora,
        }
        tickets.append(ticket)
        self._escribir_atomico(tickets)
        return ticket
