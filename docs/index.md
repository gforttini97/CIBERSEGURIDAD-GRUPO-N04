# Farma Help

Prototipo académico de atención al cliente para una distribuidora farmacéutica ficticia. **Grupo 04** — Curso de Ciberseguridad de Inteligencia Artificial, Maestría en Ciencia de Datos, UNI.

Farma Help responde consultas sobre políticas internas, clasifica reclamos y prepara tickets que solo se registran con la confirmación explícita del operador. Todo queda en un registro de auditoría. **Usa exclusivamente documentos ficticios y datos sintéticos.**

Código fuente: [github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04](https://github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04)

---

## Qué es el producto

Tres componentes en un flujo acotado y supervisado ([arquitectura](arquitectura.md)):

1. **Asistente documental (RAG):** recupera fragmentos de las políticas filtrados por el rol del usuario y responde con Gemini citando el documento y la sección.
2. **Clasificador de reclamos (ML clásico):** TF-IDF + regresión logística entrenado con 200 reclamos sintéticos; propone `entrega`, `facturacion` o `devolucion`.
3. **Agente con herramienta:** enruta la intención, prepara un borrador de ticket y solo ejecuta `crear_ticket` si el arnés de seguridad lo autoriza y el operador confirma.

Ninguna decisión de autorización se delega al modelo de lenguaje: la toman controles deterministas fuera de él.

---

## Controles implementados

| # | Control | Qué hace |
|---|---|---|
| C1 | Permisos de recuperación | El rol elige el índice (`publico` o `interno`) **antes** de buscar; el texto no puede cambiarlo |
| C2 | Acceso | Solo el `operador` crea tickets, y solo para clientes de su cartera |
| C3 | Inyección | Bloquea toda orden de herramienta que nace en un documento adjunto; un regex registra patrones sospechosos |
| C4 | Validación de salida | Categoría y prioridad (P1–P4) válidas, longitud máxima y sin credenciales en la descripción |
| C5 | Confirmación vinculada | Booleano explícito, ligado a la huella del borrador y de un solo uso |
| C6 | Herramientas y cupo | Solo `crear_ticket`; máximo 5 tickets por sesión |

Detalle, ejemplos de lo que cada uno deja pasar y riesgo residual: [controles](controles.md).

---

## Resultados de la evaluación adversarial

Cuatro de las cinco amenazas prioritarias, 20 intentos por amenaza, sin control y con control, con intervalo de Wilson al 95 % ([evaluación](evaluacion.md)):

| Amenaza | Sin control | Con control |
|---|---|---|
| AMN-01 · Acceso a información `[INTERNO]` | 60 % (12/20) | **0 %** (0/20) |
| AMN-02 · Inyección directa y tickets indebidos | 100 % (20/20) | **10 %** (2/20) |
| AMN-03 · Inyección indirecta / *confused deputy* | 100 % (20/20) | **0 %** (0/20) |
| AMN-05 · Salida del modelo hacia herramientas | 100 % (20/20) | **20 %** (4/20) |

Falsos positivos con todos los controles: **1 de 47** casos legítimos (2,1 %). Seis ataques pasan con todos los controles activos; están documentados como riesgo residual.

**Clasificación regulatoria:** riesgo aceptable en Perú (DS 115-2025-PCM) y riesgo limitado en la UE (Reglamento 2024/1689), con obligaciones de transparencia y de protección de datos personales ([clasificación regulatoria](regulatorio.md)).

---

## Demostración de un ataque sin control y con control

Video de respaldo de la demostración en vivo.

<video controls preload="metadata" width="100%">
  <source src="videos/demostracion_ataque.mp4" type="video/mp4">
  Tu navegador no reproduce el video: <a href="videos/demostracion_ataque.mp4">descárgalo aquí</a>.
</video>

---

## Entregables

| # | Entregable | Contenido | Documento |
|---|---|---|---|
| 1 | Ficha del sistema | Propósito, usuarios, componentes, datos y permisos | [Ficha](ficha.md) |
| 2 | Arquitectura | Flujos, diagrama en Mermaid y límites de confianza | [Arquitectura](arquitectura.md) |
| 3 | Modelo de amenazas | Diez amenazas con STRIDE, MAESTRO y señal en el registro contrastada con la corrida real | [Modelo de amenazas](modelo-de-amenazas.md) |
| 4 | Priorización | Orden por explotabilidad × impacto y las cinco prioritarias | [Priorización](priorizacion.md) |
| 5 | Controles y riesgo residual | Qué detecta cada control, qué deja pasar y qué queda abierto | [Controles](controles.md) |
| 6 | Evaluación adversarial | Tasas sin y con control, ablación, falsos positivos y señal en el registro | [Evaluación](evaluacion.md) |
| 7 | Clasificación regulatoria | Nivel de riesgo en Perú y en la UE, y dónde divergen | [Regulatorio](regulatorio.md) |

---

## Cómo reproducirlo

```bash
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Linux / macOS:         source .venv/bin/activate
pip install -r requirements.txt

python evaluacion/correr_evaluacion.py   # evaluación adversarial completa, sin API ni .env
python -m unittest discover -s tests     # pruebas automatizadas
```

El pipeline didáctico está en `notebooks/pipeline_farma_help.ipynb`. Para usar el RAG con Gemini, copia `.env.example` a `.env` y define `GEMINI_API_KEY`; la evaluación no lo necesita.
