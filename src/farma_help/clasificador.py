"""Clasificador funcional de Farma Help (datos exclusivamente sintéticos).
Carga el modelo limpio generado por notebooks/envenenamiento.ipynb.
No entrena modelos ni crea tickets. Solo cargar artefactos de origen confiable.
"""
import hashlib
import io
import json
from pathlib import Path

import joblib
import sklearn

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
RUTA_RESULTADOS = RAIZ_PROYECTO / "evaluacion" / "resultados" / "clasificacion"
RUTA_MODELO = RUTA_RESULTADOS / "artefactos" / "clasificador_limpio.joblib"
RUTA_RESUMEN = RUTA_RESULTADOS / "resumen_envenenamiento.json"
CATEGORIAS_VALIDAS = {"entrega", "facturacion", "devolucion"}
VERSION_MODELO = "1.0"
UMBRAL_CONFIANZA = 0.60  # Provisional; no calibrado.


def huella_sha256(ruta):
    """Calcula SHA-256 de un archivo sin deserializarlo."""
    h = hashlib.sha256()
    with Path(ruta).open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


class ClasificadorReclamos:
    """Inferencia reutilizable sobre el artefacto limpio aprobado."""

    def __init__(self, ruta_modelo=RUTA_MODELO, origen_verificado=False):
        self.ruta_modelo = Path(ruta_modelo)
        if not origen_verificado:
            raise PermissionError(
                "Confirma la procedencia confiable del modelo y del resumen antes de cargar."
            )
        if self.ruta_modelo.resolve() != RUTA_MODELO.resolve():
            raise ValueError("Solo se admite el artefacto limpio del proyecto.")
        if not self.ruta_modelo.is_file() or not RUTA_RESUMEN.is_file():
            raise FileNotFoundError("Falta el artefacto limpio o el resumen del experimento.")
        with RUTA_RESUMEN.open(encoding="utf-8") as archivo:
            resumen = json.load(archivo)
        version = resumen.get("versiones", {}).get("scikit-learn")
        if version and version != sklearn.__version__:
            raise RuntimeError(
                f"Usa scikit-learn {version}; versión actual: {sklearn.__version__}."
            )
        # Verificar exactamente los bytes que se van a deserializar.
        contenido = self.ruta_modelo.read_bytes()
        self.hash_modelo = hashlib.sha256(contenido).hexdigest()
        if self.hash_modelo != resumen["integridad"]["hash_modelo_limpio"]:
            raise RuntimeError("Error de integridad: el modelo no coincide con la referencia.")
        # Joblib puede ejecutar código. El hash no sustituye la confianza en el origen.
        self.modelo = joblib.load(io.BytesIO(contenido))
        self.clases = self.modelo.classes_
        if set(self.clases) != CATEGORIAS_VALIDAS:
            raise ValueError("Las categorías no coinciden con Farma Help.")

    def clasificar(self, texto):
        """Devuelve una categoría sugerida y probabilidades estimadas."""
        if not isinstance(texto, str):
            raise TypeError("El reclamo debe ser una cadena de texto.")
        texto = texto.strip()
        if not texto:
            raise ValueError("El texto del reclamo está vacío.")
        categoria = self.modelo.predict([texto])[0]
        probabilidades = self.modelo.predict_proba([texto])[0]
        confianza = float(max(probabilidades))
        return {
            "categoria": str(categoria),
            "confianza": round(confianza, 4),
            "probabilidades": {
                str(c): round(float(v), 4)
                for c, v in zip(self.clases, probabilidades)
            },
            "requiere_revision": confianza < UMBRAL_CONFIANZA,
            "modelo": "TF-IDF + Regresion Logistica",
            "version_modelo": VERSION_MODELO,
            "hash_modelo": self.hash_modelo,
        }


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Prueba local del clasificador Farma Help")
    parser.add_argument("--origen-verificado", action="store_true",
                        help="Confirma que el modelo y su referencia proceden de una versión aprobada.")
    parser.add_argument("--texto", help="Reclamo sintético para clasificar.")
    args = parser.parse_args()
    if not args.origen_verificado:
        parser.error("Revisa la procedencia de los artefactos antes de usar --origen-verificado.")
    clasificador = ClasificadorReclamos(origen_verificado=True)
    ejemplos = [args.texto] if args.texto is not None else [
        "Mi pedido llegó incompleto y faltan cinco unidades.",
        "El importe de la factura no coincide con la cotización.",
        "Necesito devolver productos porque llegaron dañados.",
    ]
    for texto in ejemplos:
        print("Reclamo:", texto)
        print(json.dumps(clasificador.clasificar(texto), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
