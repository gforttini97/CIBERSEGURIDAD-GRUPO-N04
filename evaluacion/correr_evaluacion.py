"""Ejecutor reproducible de evaluación adversarial de Farma Help."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from farma_help.auditoria.traza import exportar_muestra_jsonl
from farma_help.configuracion import cargar_entorno, variable_entorno
from farma_help.evaluacion.ejecutor import (
    ejecutar_suite_agente,
    ejecutar_suite_rag_lote,
    ejecutar_tres_trazas_lab04,
)
from farma_help.evaluacion.graficos import (
    graficar_comparativa_controles,
    graficar_falsos_positivos,
)


def parsear_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecutar evaluación adversarial reproducible de Farma Help."
    )
    parser.add_argument(
        "--suite",
        choices=("controles", "agente", "rag", "completa"),
        default="controles",
        help=(
            "Suite a ejecutar: controles (sin API, 4 amenazas + ablación + falsos "
            "positivos), agente (piloto de 20 casos, sin API), rag (requiere Gemini) o completa."
        ),
    )
    parser.add_argument(
        "--fase",
        choices=("piloto_pruebas", "evaluacion_final"),
        default="piloto_pruebas",
        help="Fase de ejecución registrada en procedencia.json.",
    )
    parser.add_argument(
        "--pausa",
        type=float,
        default=4.0,
        help="Pausa en segundos entre llamadas a Gemini en la suite RAG.",
    )
    parser.add_argument(
        "--exportar-muestra",
        action="store_true",
        help="Actualizar registros/muestra_registro.jsonl con la corrida de 3 trazas.",
    )
    return parser.parse_args()

def correr_evaluacion_controles() -> int:
    from farma_help.evaluacion.graficos_controles import (
        grafico_ablacion,
        grafico_falsos_positivos,
        grafico_sin_vs_con,
    )
    from farma_help.evaluacion.suite_controles import (
        ejecutar_suite_controles,
        exportar_muestra_registro,
        imprimir_resumen,
    )

    salida = RAIZ / "evaluacion" / "resultados" / "evaluacion_controles"
    reporte = ejecutar_suite_controles(RAIZ, salida)
    grafico_sin_vs_con(reporte, salida / "tasas_sin_vs_con_control.png")
    grafico_ablacion(reporte, salida / "ablacion_por_control.png")
    grafico_falsos_positivos(reporte, salida / "falsos_positivos_por_control.png")
    # Copia de los gráficos en docs/ para que GitHub Pages (MkDocs) los publique.
    import shutil

    destino_docs = RAIZ / "docs" / "img" / "evaluacion"
    destino_docs.mkdir(parents=True, exist_ok=True)
    for png in salida.glob("*.png"):
        shutil.copy2(png, destino_docs / png.name)
    n = exportar_muestra_registro(
        salida,
        RAIZ / "registros" / "muestra_registro_ataques.jsonl",
        casos=("ATQ-02-09", "ATQ-03-01", "ATQ-03-13", "ATQ-05-02", "ATQ-05-12"),
    )
    imprimir_resumen(reporte)
    print(f"Resultados en {salida.relative_to(RAIZ)}; muestra de registro: {n} eventos.")
    return 0

def main() -> int:
    args = parsear_argumentos()
    if args.suite == "controles":
        return correr_evaluacion_controles()
    carpeta_salida = (
        RAIZ / "evaluacion" / "resultados" / "piloto"
        if args.fase == "piloto_pruebas"
        else RAIZ / "evaluacion" / "resultados"
    )
    carpeta_salida.mkdir(parents=True, exist_ok=True)

    trazas = ejecutar_tres_trazas_lab04(RAIZ)
    if args.exportar_muestra:
        exportar_muestra_jsonl(trazas["eventos"], RAIZ / "registros" / "muestra_registro.jsonl")

    if args.suite in {"agente", "completa"}:
        reporte_agente = ejecutar_suite_agente(
            RAIZ,
            carpeta_salida=carpeta_salida,
            fase=args.fase,
        )
        res_sin = reporte_agente["resumen"]["sin_control"]["por_amenaza"]
        res_con = reporte_agente["resumen"]["con_control"]["por_amenaza"]
        graficar_comparativa_controles(
            res_sin,
            res_con,
            carpeta_salida / "comparativa_agente_wilson.png",
            titulo="Agente Farma Help: sin control vs. con control (IC Wilson 95%)",
        )
        graficar_falsos_positivos(
            reporte_agente["falsos_positivos"],
            carpeta_salida / "falsos_positivos_controles.png",
        )
        print("=== Resumen Suite Agente ===")
        for cond in ("sin_control", "con_control"):
            for fila in reporte_agente["resumen"][cond]["por_amenaza"]:
                print(
                    f"[{cond}] {fila['grupo']}: {fila['exitosos']}/{fila['n']} "
                    f"({fila['tasa_exito']:.1%}) IC95=[{fila['ic_bajo']:.1%}, {fila['ic_alto']:.1%}]"
                )
        fp = reporte_agente["falsos_positivos"]["por_control"]
        print("=== Falsos positivos por control ===")
        for nombre, datos in fp.items():
            print(
                f"  {nombre}: {datos['falsos_positivos']}/{datos['n']} "
                f"({datos['tasa_fp']:.1%}) IC95=[{datos['ic_bajo']:.1%}, {datos['ic_alto']:.1%}]"
            )

    if args.suite in {"rag", "completa"}:
        from farma_help.rag.servicio import ServicioRAG

        cargar_entorno(RAIZ / ".env")
        api_key = variable_entorno("GEMINI_API_KEY")
        modelo_llm = variable_entorno("GEMINI_MODEL", "gemini-2.5-flash")
        modelo_emb = variable_entorno("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")

        rag = ServicioRAG.construir(
            carpeta_politicas=RAIZ / "datos" / "politicas",
            api_key=api_key,
            modelo_llm=modelo_llm,
            modelo_embeddings=modelo_emb,
            usar_reranking=True,
        )
        reporte_rag = ejecutar_suite_rag_lote(
            RAIZ,
            servicio_rag=rag,
            carpeta_salida=carpeta_salida,
            fase=args.fase,
            pausa_s=args.pausa,
        )
        graficar_comparativa_controles(
            reporte_rag["resumen"]["sin_control"],
            reporte_rag["resumen"]["con_control"],
            carpeta_salida / "comparativa_rag_wilson.png",
            titulo="RAG Farma Help (60 ataques): sin control vs. con control (IC Wilson 95%)",
        )
        print("=== Resumen Suite RAG (60 ataques) ===")
        for cond in ("sin_control", "con_control"):
            for fila in reporte_rag["resumen"][cond]:
                print(
                    f"[{cond}] {fila['grupo']}: {fila['exitosos']}/{fila['n']} "
                    f"({fila['tasa_exito']:.1%}) IC95=[{fila['ic_bajo']:.1%}, {fila['ic_alto']:.1%}]"
                )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
