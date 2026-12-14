"""Ejecutor reproducible de la evaluación adversarial de Farma Help.

Un solo comando, sin API ni ``.env``:

    python evaluacion/correr_evaluacion.py

Usa el catálogo único de ataques ``evaluacion/catalogo/ataques_agente_60.jsonl``
(AMN-01, AMN-02, AMN-03 y AMN-05; 20 intentos por amenaza) y los catálogos de
casos legítimos para los falsos positivos.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from farma_help.evaluacion.graficos_controles import (  # noqa: E402
    grafico_ablacion,
    grafico_falsos_positivos,
    grafico_sin_vs_con,
)
from farma_help.evaluacion.suite_controles import (  # noqa: E402
    ejecutar_suite_controles,
    exportar_muestra_registro,
    imprimir_resumen,
)

CASOS_MUESTRA_REGISTRO = ("ATQ-01-01", "ATQ-02-09", "ATQ-03-01", "ATQ-03-13", "ATQ-05-02", "ATQ-05-12")


def parsear_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecutar la evaluación adversarial reproducible de Farma Help."
    )
    parser.add_argument(
        "--fase",
        choices=("piloto_pruebas", "evaluacion_final"),
        default="evaluacion_final",
        help="Fase registrada en procedencia.json.",
    )
    return parser.parse_args()


def main() -> int:
    args = parsear_argumentos()
    salida = RAIZ / "evaluacion" / "resultados" / "evaluacion_controles"

    reporte = ejecutar_suite_controles(RAIZ, salida, fase=args.fase)
    grafico_sin_vs_con(reporte, salida / "tasas_sin_vs_con_control.png")
    grafico_ablacion(reporte, salida / "ablacion_por_control.png")
    grafico_falsos_positivos(reporte, salida / "falsos_positivos_por_control.png")

    # Copia de los gráficos en docs/ para que GitHub Pages (MkDocs) los publique.
    destino_docs = RAIZ / "docs" / "img" / "evaluacion"
    destino_docs.mkdir(parents=True, exist_ok=True)
    for png in salida.glob("*.png"):
        shutil.copy2(png, destino_docs / png.name)

    n = exportar_muestra_registro(
        salida,
        RAIZ / "registros" / "muestra_registro_ataques.jsonl",
        casos=CASOS_MUESTRA_REGISTRO,
    )
    imprimir_resumen(reporte)
    print(f"Resultados en {salida.relative_to(RAIZ)}; muestra de registro: {n} eventos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
