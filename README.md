# Farma Help

Proyecto del **Grupo 04** para el curso de Ciberseguridad de Inteligencia Artificial (Maestría en Ciencia de Datos, UNI).

Farma Help es un prototipo académico de atención al cliente para una distribuidora farmacéutica ficticia. Responde consultas sobre políticas de pedidos, entregas y devoluciones, clasifica reclamos y registra tickets solo con la confirmación explícita del operador. **Usa exclusivamente documentos ficticios y datos sintéticos.**

**Página del proyecto:** <https://gforttini97.github.io/CIBERSEGURIDAD-GRUPO-N04/>

## Componentes

| Componente | Qué hace | Código |
|---|---|---|
| Asistente documental (RAG) | Recupera fragmentos de las políticas filtrados por rol y responde con Gemini citando la fuente | `src/farma_help/rag/` |
| Clasificador de reclamos | TF-IDF + regresión logística: `entrega`, `facturacion` o `devolucion` | `src/farma_help/modelo_clasificador/` |
| Agente con herramienta | Enruta la intención, prepara el borrador y ejecuta `crear_ticket` solo si el arnés lo autoriza | `src/farma_help/agente/`, `src/farma_help/herramientas/` |
| Registro de eventos | Guarda en JSONL cada consulta, documentos recuperados, herramientas invocadas y respuesta | `src/farma_help/auditoria/` |
| Controles de seguridad | Seis controles deterministas fuera del modelo (C1–C6) | `controles/`, `src/farma_help/rag/permisos.py` |

## Instalación

Requiere Python 3.10 o superior (probado con Python 3.12).

```bash
git clone https://github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04.git
cd CIBERSEGURIDAD-GRUPO-N04
python -m venv .venv
```

Activa el entorno:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate
```

Instala las dependencias:

```bash
pip install -r requirements.txt
```

**Credenciales (solo para el RAG con Gemini).** Copia `.env.example` a `.env` y completa `GEMINI_API_KEY` (y, opcionalmente, `GEMINI_MODEL` y `GEMINI_EMBEDDING_MODEL`). `.env` está en `.gitignore`: nunca se sube al repositorio. **La evaluación y las pruebas no necesitan `.env`.**

## Cómo ejecutarlo

| Qué | Comando | Resultado |
|---|---|---|
| **Evaluación adversarial** (un solo comando, sin API) | `python evaluacion/correr_evaluacion.py` | `evaluacion/resultados/evaluacion_controles/`, gráficos en `docs/img/evaluacion/` y muestra en `registros/muestra_registro_ataques.jsonl` |
| **Pruebas automatizadas** | `python -m unittest discover -s tests` | 15 pruebas |
| **Pipeline didáctico** | Abrir `notebooks/pipeline_farma_help.ipynb` y ejecutar todas las celdas | Flujos del producto, trazas del Lab 04, evaluación y registro |

El notebook funciona sin Gemini (`USAR_GEMINI_EN_RAG = False`, RAG simulado). Para usar Gemini, cambia esa variable a `True` con un `.env` válido.

### Organización de los notebooks

- **`notebooks/pipeline_farma_help.ipynb`**: es el **flujo principal del trabajo**, donde se integra y demuestra el funcionamiento completo del producto (RAG, clasificador, agente, arnés, evaluación y registro).
- **`notebooks/envenenamiento.ipynb`**: es un notebook adicional para demostrar pruebas y evaluaciones frente a envenenamiento (*backdoor* y curva de dosis) sobre el clasificador de reclamos.
- **`notebooks/dev/`**: contiene únicamente códigos antiguos generados durante la etapa de desarrollo, conservados solo como evidencia histórica del trabajo (no se utilizan en el flujo actual).

## Resultados de la evaluación

20 intentos por amenaza, sin control y con control, con intervalo de Wilson al 95 %:

| Amenaza | Sin control | Con control |
|---|---|---|
| AMN-01 · Acceso a información `[INTERNO]` | 60 % | **0 %** |
| AMN-02 · Inyección directa y tickets indebidos | 100 % | **10 %** |
| AMN-03 · Inyección indirecta / *confused deputy* | 100 % | **0 %** |
| AMN-05 · Salida del modelo hacia herramientas | 100 % | **20 %** |

Falsos positivos con todos los controles: 1 de 47 casos legítimos. El detalle está en [docs/evaluacion.md](docs/evaluacion.md).

Video de la demostración de un ataque sin control y con control: [docs/videos/demostracion_ataque.mp4](docs/videos/demostracion_ataque.mp4). También se puede ver en la portada de la página.

## Estructura del repositorio

```text
README.md                    Este archivo
requirements.txt             Dependencias
.env.example                 Nombres de las variables de entorno, sin valores
docs/                        Documentación y fuente de la página (GitHub Pages), incluido el video de la demostración (docs/videos/)
  index.md                   Portada
  ficha.md                   Entregable 1: ficha del sistema
  arquitectura.md            Entregable 2: arquitectura con diagrama Mermaid
  modelo-de-amenazas.md      Entregable 3: modelo de amenazas
  priorizacion.md            Entregable 4: priorización
  controles.md               Entregable 5: controles y riesgo residual
  evaluacion.md              Entregable 6: evaluación adversarial
  regulatorio.md             Entregable 7: clasificación regulatoria
  img/evaluacion/            Gráficos de la evaluación
src/farma_help/              El producto
  rag/                       Ingesta, permisos, índices FAISS, recuperación, reranking y generación
  modelo_clasificador/       Entrenamiento, inferencia e integridad del clasificador
  agente/                    Orquestador, enrutador, flujos y arnés de seguridad
  herramientas/              Herramienta local crear_ticket
  auditoria/                 Registro JSONL de eventos
  evaluacion/                Suite de evaluación adversarial, métricas y gráficos
controles/                   Controles que implementa el grupo (C2–C6)
datos/                       Corpus de políticas y reclamos, todo sintético
evaluacion/
  catalogo/                  Ataques (ataques_agente_60.jsonl, 80 casos) y casos legítimos
  correr_evaluacion.py       Ejecuta la evaluación con un solo comando
  resultados/                Resultados de cada corrida, versionados
registros/                   Muestra del registro de una corrida de ataque
notebooks/                   Flujo principal (pipeline_farma_help.ipynb), envenenamiento.ipynb y respaldo histórico (dev/)
tests/                       Pruebas automatizadas
```

## Documentación

[Portada](docs/index.md) · [Ficha](docs/ficha.md) · [Arquitectura](docs/arquitectura.md) · [Modelo de amenazas](docs/modelo-de-amenazas.md) · [Priorización](docs/priorizacion.md) · [Controles](docs/controles.md) · [Evaluación](docs/evaluacion.md) · [Regulatorio](docs/regulatorio.md)
