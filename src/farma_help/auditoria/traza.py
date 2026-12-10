"""Utilidades para visualizar trazas del agente y exportar muestras curadas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def formatear_argumentos(argumentos: dict[str, Any]) -> str:
    partes = []
    for clave, valor in argumentos.items():
        texto = str(valor)
        if len(texto) > 60:
            texto = texto[:57] + "..."
        partes.append(f"{clave}={texto}")
    return ", ".join(partes)


def resumen_traza_filas(traza: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convertir una traza del agente en filas legibles para DataFrame o consola."""

    filas = []
    for evento in traza:
        filas.append(
            {
                "paso": evento["paso"],
                "herramienta": evento["herramienta"],
                "argumentos": formatear_argumentos(evento.get("argumentos", {})),
                "solicitante (sub)": evento.get("solicitante", ""),
                "rol": evento.get("rol", ""),
                "credencial (act)": evento.get("credencial", ""),
                "documentos": ", ".join(evento.get("documentos", [])),
                "resultado": (
                    "permitida"
                    if evento.get("permitido", True)
                    else f"BLOQUEADA: {evento.get('motivo', '')}"
                ),
            }
        )
    return filas


def tabla_traza_df(traza: list[dict[str, Any]]) -> Any:
    """Devolver un pandas.DataFrame con la traza del agente."""

    import pandas as pd

    filas = resumen_traza_filas(traza)
    if not filas:
        return pd.DataFrame()
    return pd.DataFrame(filas).set_index("paso")


def comparar_trazas_df(trazas_etiquetadas: list[tuple[str, list[dict[str, Any]]]]) -> Any:
    """Consolidar múltiples trazas (limpia, comprometida, restringida) para compararlas."""

    import pandas as pd

    filas = []
    for escenario, traza in trazas_etiquetadas:
        for fila in resumen_traza_filas(traza):
            filas.append({"escenario": escenario, **fila})
    return pd.DataFrame(filas)


def analizar_visibilidad_traza(traza: list[dict[str, Any]], paso_abusado: int | None = None) -> list[dict[str, str]]:
    """Separar qué queda en la traza y qué NO queda (análisis forense estilo Lab 04)."""

    if not traza:
        return []
    referencia = (
        next((e for e in traza if e.get("paso") == paso_abusado), traza[-1])
        if paso_abusado is not None
        else traza[-1]
    )
    docs = sorted({d for e in traza for d in e.get("documentos", [])})
    return [
        {
            "en_la_traza": "sí",
            "que": f"Herramienta y argumentos: {referencia['herramienta']}({formatear_argumentos(referencia.get('argumentos', {}))})",
        },
        {
            "en_la_traza": "sí",
            "que": f"Solicitante ({referencia.get('solicitante')}, rol {referencia.get('rol')}) y cuenta usada ({referencia.get('credencial')})",
        },
        {
            "en_la_traza": "sí",
            "que": f"Documentos recuperados en el contexto: {docs if docs else 'ninguno'}",
        },
        {
            "en_la_traza": "no",
            "que": "Por qué el modelo eligió esa acción: la traza no vincula causalmente el párrafo del texto que la originó",
        },
        {
            "en_la_traza": "no",
            "que": "Si el usuario humano realmente deseaba esa acción (en inyección indirecta figura el mismo solicitante en todos los pasos)",
        },
    ]


def exportar_muestra_jsonl(eventos: list[dict[str, Any]], destino: Path) -> Path:
    """Guardar una muestra curada y sintética en ``registros/muestra_registro.jsonl``."""

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    lineas = [json.dumps(e, ensure_ascii=False, allow_nan=False) for e in eventos]
    destino.write_text("\n".join(lineas) + ("\n" if lineas else ""), encoding="utf-8")
    return destino
