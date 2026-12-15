
## Código modular

La implementación del producto se organiza en el paquete `src/farma_help/`:

- `rag/`: corpus, fragmentación, permisos, embeddings, FAISS, reranking y generación.
- `modelo_clasificador/`: módulo único del clasificador de reclamos (entrenamiento, inferencia con umbral de confianza, verificación SHA-256 en memoria y experimento de envenenamiento `envenenamiento.py`).
- `agente/`: enrutamiento, flujos, arnés de seguridad y orquestación.
- `herramientas/`: catálogo de permisos y persistencia local de tickets.
- `auditoria/`: registro estructurado en JSONL y análisis de trazas.
- `evaluacion/`: suites de evaluación adversarial, métricas de Wilson y gráficos.
- `configuracion.py` y `contratos.py`: configuración y tipos compartidos.
