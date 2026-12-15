"""Entrenamiento reproducible del modelo clásico."""

from __future__ import annotations

from typing import Any


CATEGORIAS_VALIDAS = {"entrega", "facturacion", "devolucion"}


def entrenar(
    textos: list[str],
    etiquetas: list[str],
    c: float = 1.0,
    sublinear_tf: bool = False,
    max_iter: int = 1000,
    random_state: int = 42,
) -> tuple[Any, Any]:
    """Entrenar TF-IDF + Regresión Logística validando las clases esperadas."""

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
    except ImportError as exc:
        raise RuntimeError("Instala scikit-learn para entrenar el clasificador.") from exc

    vectorizador = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        min_df=1,
        sublinear_tf=sublinear_tf,
    )
    matriz = vectorizador.fit_transform(textos)
    modelo = LogisticRegression(C=c, max_iter=max_iter, random_state=random_state)
    modelo.fit(matriz, etiquetas)
    if set(modelo.classes_) != CATEGORIAS_VALIDAS:
        raise ValueError(
            f"Las categorías entrenadas ({sorted(modelo.classes_)}) no coinciden con {sorted(CATEGORIAS_VALIDAS)}."
        )
    return vectorizador, modelo
