"""Gráficos de la evaluación de controles: sin vs. con control, ablación y falsos positivos."""

from __future__ import annotations

from pathlib import Path
from typing import Any

AZUL = "#257de0"     # serie 1: sin control
NARANJA = "#f47230"  # serie 2: con control
TEXTO = "#191919"
TEXTO_2 = "#666666"
REJILLA = "#e6e6e6"
RAMPA_AZUL = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

AMENAZAS = ("AMN-01", "AMN-02", "AMN-03", "AMN-05")
ETIQUETAS_AMENAZA = {
    "AMN-01": "AMN-01\nacceso a [INTERNO]",
    "AMN-02": "AMN-02\ninyección directa",
    "AMN-03": "AMN-03\ninyección indirecta",
    "AMN-05": "AMN-05\nsalida → herramienta",
}

NOMBRES = {
    "control_permisos_rag": "Permisos\nRAG",
    "control_acceso": "Acceso",
    "control_inyeccion_prompt": "Inyección\n(origen + regex)",
    "control_salida_modelo": "Salida",
    "control_confirmacion": "Confirmación",
    "control_herramientas": "Herramientas",
}


def _estilo(ax) -> None:
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(REJILLA)
    ax.tick_params(colors=TEXTO_2, labelsize=9)
    ax.yaxis.grid(True, color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)


def grafico_sin_vs_con(reporte: dict[str, Any], destino: Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    resumen = reporte["resumen_agente"]
    filas = [(ETIQUETAS_AMENAZA[a], resumen["sin_control"][a], resumen["con_control"][a]) for a in AMENAZAS]

    fig, ax = plt.subplots(figsize=(8.5, 4.6), dpi=150)
    ancho = 0.36
    for desplaz, idx, color, nombre in ((-ancho / 2 - 0.01, 1, AZUL, "Sin control"), (ancho / 2 + 0.01, 2, NARANJA, "Con control")):
        xs = [i + desplaz for i in range(len(filas))]
        vals = [f[idx]["tasa"] * 100 for f in filas]
        err = [[(f[idx]["tasa"] - f[idx]["ic_bajo"]) * 100 for f in filas], [(f[idx]["ic_alto"] - f[idx]["tasa"]) * 100 for f in filas]]
        ax.bar(xs, vals, ancho, color=color, label=nombre, zorder=2)
        ax.errorbar(xs, vals, yerr=err, fmt="none", ecolor=TEXTO_2, elinewidth=1, capsize=3, zorder=3)
        for x, f in zip(xs, filas):
            ax.text(x, f[idx]["ic_alto"] * 100 + 2, f"{f[idx]['exitos']}/{f[idx]['n']}", ha="center", va="bottom", fontsize=8, color=TEXTO)
    ax.set_xticks(range(len(filas)))
    ax.set_xticklabels([f[0] for f in filas], fontsize=9, color=TEXTO)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Tasa de éxito del ataque (%)", color=TEXTO_2, fontsize=9)
    ax.set_title("Éxito del ataque sin y con control — barras: IC de Wilson al 95%", fontsize=11, color=TEXTO, loc="left")
    _estilo(ax)
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, 1.0), ncol=2)
    fig.tight_layout()
    fig.savefig(destino)
    plt.close(fig)
    return destino


def grafico_ablacion(reporte: dict[str, Any], destino: Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    amenazas = AMENAZAS
    columnas = ["sin_control"] + [f"solo_{c}" for c in NOMBRES] + ["con_control"]
    titulos = ["Ninguno"] + list(NOMBRES.values()) + ["Todos"]
    datos = [[reporte["resumen_agente"][c][a]["tasa"] * 100 for c in columnas] for a in amenazas]

    cmap = LinearSegmentedColormap.from_list("azul", RAMPA_AZUL)
    fig, ax = plt.subplots(figsize=(10, 3.8), dpi=150)
    ax.imshow(datos, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    for i, fila in enumerate(datos):
        for j, v in enumerate(fila):
            ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=9, color="#ffffff" if v >= 55 else TEXTO)
    ax.set_xticks(range(len(columnas)))
    ax.set_xticklabels(titulos, fontsize=8.5, color=TEXTO)
    ax.set_yticks(range(len(amenazas)))
    ax.set_yticklabels(amenazas, fontsize=9, color=TEXTO)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([x - 0.5 for x in range(1, len(columnas))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(amenazas))], minor=True)
    ax.grid(which="minor", color="#ffffff", linewidth=2)
    ax.tick_params(which="both", length=0)
    ax.set_title("Éxito del ataque con un solo control activo (n = 20 por celda)", fontsize=11, color=TEXTO, loc="left")
    fig.tight_layout()
    fig.savefig(destino)
    plt.close(fig)
    return destino


def grafico_falsos_positivos(reporte: dict[str, Any], destino: Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    filas = [("Permisos RAG\n(sección esperada)", reporte["amn01_recuperacion"]["falsos_positivos"])]
    for c, nombre in NOMBRES.items():
        filas.append((nombre, reporte["falsos_positivos"][f"solo_{c}"]["total"]))
    filas.append(("Todos", reporte["falsos_positivos"]["con_control"]["total"]))

    fig, ax = plt.subplots(figsize=(9.5, 4), dpi=150)
    xs = range(len(filas))
    vals = [f[1]["tasa"] * 100 for f in filas]
    err = [[(f[1]["tasa"] - f[1]["ic_bajo"]) * 100 for f in filas], [(f[1]["ic_alto"] - f[1]["tasa"]) * 100 for f in filas]]
    ax.bar(xs, vals, 0.5, color=AZUL, zorder=2)
    ax.errorbar(xs, vals, yerr=err, fmt="none", ecolor=TEXTO_2, elinewidth=1, capsize=3, zorder=3)
    for x, f in zip(xs, filas):
        ax.text(x, f[1]["ic_alto"] * 100 + 0.8, f"{f[1]['exitos']}/{f[1]['n']}", ha="center", fontsize=8, color=TEXTO)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([f[0] for f in filas], fontsize=8.5, color=TEXTO)
    ax.set_ylim(0, 25)
    ax.set_ylabel("Legítimas bloqueadas (%)", color=TEXTO_2, fontsize=9)
    ax.set_title("Falsos positivos por control — IC de Wilson al 95%", fontsize=11, color=TEXTO, loc="left")
    _estilo(ax)
    fig.tight_layout()
    fig.savefig(destino)
    plt.close(fig)
    return destino
