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
        choices=("agente", "rag", "completa"),
        default="agente",
        help="Suite a ejecutar: agente (sin API), rag (requiere Gemini) o completa.",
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


def main() -> int:
    args = parsear_argumentos()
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
