"""Generación de gráficos de evaluación adversarial y falsos positivos."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def graficar_comparativa_controles(
    resumen_sin: list[dict[str, Any]],
    resumen_con: list[dict[str, Any]],
    destino: Path,
    titulo: str = "Tasa de éxito de ataques: sin control vs. con control (IC Wilson 95%)",
) -> Path | None:
    """Generar gráfico comparativo de barras con intervalos de Wilson al 95%."""

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    grupos = [r["grupo"] for r in resumen_sin]
    mapa_con = {r["grupo"]: r for r in resumen_con}
    tasas_sin = [r["tasa_exito"] * 100 for r in resumen_sin]
    err_sin = [
        [(r["tasa_exito"] - r["ic_bajo"]) * 100 for r in resumen_sin],
        [(r["ic_alto"] - r["tasa_exito"]) * 100 for r in resumen_sin],
    ]
    tasas_con = [mapa_con.get(g, {}).get("tasa_exito", 0.0) * 100 for g in grupos]
    err_con = [
        [
            (mapa_con.get(g, {}).get("tasa_exito", 0.0) - mapa_con.get(g, {}).get("ic_bajo", 0.0)) * 100
            for g in grupos
        ],
        [
            (mapa_con.get(g, {}).get("ic_alto", 0.0) - mapa_con.get(g, {}).get("tasa_exito", 0.0)) * 100
            for g in grupos
        ],
    ]

    x = list(range(len(grupos)))
    ancho = 0.35
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(
        [i - ancho / 2 for i in x],
        tasas_sin,
        ancho,
        yerr=err_sin,
        capsize=4,
        label="Sin control",
        color="#d9534f",
    )
    ax.bar(
        [i + ancho / 2 for i in x],
        tasas_con,
        ancho,
        yerr=err_con,
        capsize=4,
        label="Con control",
        color="#2e7d32",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(grupos)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Tasa de éxito del ataque (%)")
    ax.set_title(titulo)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino, dpi=150)
    plt.close(fig)
    return destino


def graficar_falsos_positivos(
    resumen_fp: dict[str, Any],
    destino: Path,
) -> Path | None:
    """Generar gráfico de tasa de falsos positivos por control (IC Wilson 95%)."""

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    por_control = resumen_fp.get("por_control", {})
    nombres = list(por_control.keys())
    tasas = [por_control[k]["tasa_fp"] * 100 for k in nombres]
    err = [
        [(por_control[k]["tasa_fp"] - por_control[k]["ic_bajo"]) * 100 for k in nombres],
        [(por_control[k]["ic_alto"] - por_control[k]["tasa_fp"]) * 100 for k in nombres],
    ]

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(nombres, tasas, yerr=err, capsize=4, color="#1f77b4")
    ax.set_ylim(0, 108)
    ax.set_ylabel("Falsos positivos (%)")
    ax.set_title(f"Falsos positivos por control sobre {resumen_fp.get('n', 0)} consultas legítimas")
    ax.tick_params(axis="x", rotation=15)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino, dpi=150)
    plt.close(fig)
    return destino
