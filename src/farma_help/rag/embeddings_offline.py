"""Embeddings léxicos locales para evaluar la recuperación sin consumir la API.

Sirven solo para la evaluación reproducible de controles: permiten medir si un
fragmento ``[INTERNO]`` llega al contexto del modelo con y sin el control de
permisos, usando los mismos ``IndicesFAISS`` y ``RecuperadorSemantico`` del
producto. No reemplazan a los embeddings de Gemini en el producto: la similitud
léxica (n-gramas de caracteres) recupera distinto que la semántica, y eso se
declara como límite en ``docs/evaluacion.md``.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np


class GeneradorEmbeddingsLexicos:
    """TF-IDF de n-gramas de caracteres, normalizado L2 (coseno con IndexFlatIP)."""

    def __init__(self, ngram_range: tuple[int, int] = (3, 5)):
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizador = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=ngram_range,
            sublinear_tf=True,
            lowercase=True,
        )
        self._ajustado = False

    def codificar_documentos(self, textos: Sequence[str]) -> np.ndarray:
        matriz = self.vectorizador.fit_transform(list(textos))
        self._ajustado = True
        return np.ascontiguousarray(matriz.toarray(), dtype=np.float32)

    def codificar_consultas(self, textos: Sequence[str]) -> np.ndarray:
        if not self._ajustado:
            raise RuntimeError("Primero se deben codificar los documentos del corpus.")
        matriz = self.vectorizador.transform(list(textos))
        return np.ascontiguousarray(matriz.toarray(), dtype=np.float32)
