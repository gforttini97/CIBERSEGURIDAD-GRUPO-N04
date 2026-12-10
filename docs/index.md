# Farma Help

Prototipo académico de atención al cliente para una distribuidora farmacéutica ficticia (**Grupo 04** — Curso de Ciberseguridad de Inteligencia Artificial, Maestría en Ciencia de Datos, UNI).

El sistema responde consultas sobre políticas internas, clasifica reclamos y prepara tickets locales con confirmación explícita del operador y registro de auditoría, utilizando exclusivamente documentos ficticios y datos sintéticos.

---

## Qué es el producto

Farma Help integra tres componentes principales en un flujo acotado y supervisado:

1. **Asistente documental (RAG):** recupera fragmentos autorizados de políticas sintéticas filtrados por el rol del usuario, aplica reordenamiento opcional y genera respuestas sustentadas con citas (`src/farma_help/rag/`).
2. **Clasificador de reclamos (ML clásico):** modelo TF-IDF + Regresión Logística entrenado con ejemplos sintéticos que asigna cada reclamo a `entrega`, `facturacion` o `devolucion` (`src/farma_help/modelo_clasificador/`).
3. **Agente con herramientas y auditoría:** orquesta el enrutamiento de intenciones, valida reglas y confirmación explícita del operador antes de invocar la herramienta local `crear_ticket`, y registra los eventos en formato JSONL (`src/farma_help/agente/`, `src/farma_help/herramientas/`, `src/farma_help/auditoria/`).

---

## Controles de seguridad implementados

El sistema incorpora controles modulares en `controles/` que reducen la superficie de ataque del agente:

- **Control de acceso por rol** (`controles/control_acceso.py`): valida el rol del sistema y las capacidades permitidas (`consulta_politica`, `clasificacion_reclamo`, `creacion_ticket`), además de filtrar el corpus por nivel de acceso (`publico` vs `interno`).
- **Defensa contra inyección de prompt** (`controles/control_inyeccion_prompt.py`): envuelve los fragmentos recuperados como datos (`<documento_dato>`) y detecta patrones de inyección.
- **Validación de salida del modelo** (`controles/control_salida_modelo.py`): verifica categoría, prioridad (`P1`, `P2`, `P3`) y descripción antes de preparar el borrador del ticket.
- **Confirmación explícita** (`controles/control_confirmacion.py`): exige confirmación booleana externa al modelo antes de crear un ticket.
- **Lista permitida de herramientas** (`controles/control_herramientas.py`): restringe la ejecución únicamente a `crear_ticket`.

---

## Entregables del proyecto

| # | Entregable | Descripción | Documento |
|---|---|---|---|
| 1 | **Ficha del sistema** | Propósito, componentes, origen de datos sintéticos y permisos | [Ficha del sistema](ficha.md) |
| 2 | **Arquitectura** | Flujos, diagrama en Mermaid y límites de confianza | [Arquitectura](arquitectura.md) |
| 3 | **Modelo de amenazas** | Inventario STRIDE / MAESTRO y señal contrastada en registro | [Modelo de amenazas](modelo-de-amenazas.md) |
| 4 | **Priorización** | Ordenamiento por explotabilidad e impacto (top 5) | [Priorización](priorizacion.md) |
| 5 | **Controles y riesgo residual** | Qué detecta cada control, qué deja pasar y riesgo residual | [Controles](controles.md) |
| 6 | **Evaluación adversarial** | Medición sin/con control, IC de Wilson al 95% y falsos positivos | [Evaluación](evaluacion.md) |
| 7 | **Clasificación regulatoria** | Nivel de riesgo bajo normativa peruana y reglamento europeo | [Clasificación regulatoria](regulatorio.md) |

---

## Cómo reproducir el proyecto

1. **Instalar dependencias:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Configurar variables de entorno:** copiar `.env.example` a `.env` (excluido por `.gitignore`) y definir `GEMINI_API_KEY`, `GEMINI_MODEL` y `GEMINI_EMBEDDING_MODEL`.
3. **Ejecutar el pipeline didáctico:** abrir y ejecutar `notebooks/pipeline_farma_help.ipynb`.
4. **Ejecutar pruebas unitarias:**
   ```bash
   python -m unittest discover -s tests
   ```
5. **Ejecutar la evaluación adversarial:** correr `evaluacion/correr_evaluacion.py` (los resultados y gráficos se versionan en `evaluacion/resultados/`).
