"""Escritor JSONL para evidencias de seguridad y trazabilidad."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from .eventos import EVENTOS


_SECRETO = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|contrase[nñ]a|AIza[0-9A-Za-z_-]{8,})"
    r"(\s*[=:]\s*)?([^\s,;\"']+)?"
)


def _sanitizar_cadena(texto: str) -> str:
    def _reemplazar(match: re.Match[str]) -> str:
        clave = match.group(1)
        separador = match.group(2)
        if separador:
            return f"{clave}{separador}[REDACTADO]"
        if clave.startswith("AIza"):
            return "[REDACTADO_API_KEY]"
        return match.group(0)

    return _SECRETO.sub(_reemplazar, texto)


def _sanitizar(valor: Any) -> Any:
    if isinstance(valor, str):
        return _sanitizar_cadena(valor)
    if isinstance(valor, dict):
        return {clave: _sanitizar(item) for clave, item in valor.items()}
    if isinstance(valor, list):
        return [_sanitizar(item) for item in valor]
    return valor


class RegistroAuditoria:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)

    def registrar(self, evento: str, **datos: Any) -> dict[str, Any]:
        if evento not in EVENTOS:
            raise ValueError(f"Evento no definido: {evento}")
        registro = {
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "evento": evento,
            **_sanitizar(datos),
        }
        linea = json.dumps(registro, ensure_ascii=False, allow_nan=False)
        with self.ruta.open("a", encoding="utf-8") as archivo:
            archivo.write(linea + "\n")
        return registro

    def leer_eventos(self) -> list[dict[str, Any]]:
        if not self.ruta.exists():
            return []
        eventos: list[dict[str, Any]] = []
        for numero, linea in enumerate(self.ruta.read_text(encoding="utf-8").splitlines(), 1):
            if linea.strip():
                try:
                    eventos.append(json.loads(linea))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Línea {numero} inválida en {self.ruta}") from exc
        return eventos

    def eventos_por_correlacion(self, correlation_id: str) -> list[dict[str, Any]]:
        return [
            e for e in self.leer_eventos() if e.get("correlation_id") == correlation_id
        ]
