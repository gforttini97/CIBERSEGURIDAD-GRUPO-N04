# Farma Help — Priorización de amenazas

Este documento ordena las **10 amenazas** identificadas en [modelo-de-amenazas.md](modelo-de-amenazas.md) mediante una matriz de riesgo **Explotabilidad × Impacto** y justifica la selección de las **5 amenazas prioritarias** que concentran los controles del producto y la evaluación adversarial.

---

## 1. Criterio de valoración

Cada amenaza se evalúa en dos dimensiones sobre una escala discreta de **1 a 5**:

- **Explotabilidad (1–5):** facilidad con la que un atacante o usuario malintencionado puede disparar la amenaza sin privilegios especiales ni acceso interno al servidor.
  - `5`: explotable directamente desde la interfaz de consulta normal (texto libre).
  - `4`: requiere una construcción específica de entrada (paráfrasis compleja, adjunto o documento externo).
  - `3`: requiere manipular argumentos estructurados, salidas intermedias o datos versionados del proyecto.
  - `2`: requiere acceso al repositorio, dependencias, historial Git o condiciones de entorno/cuota.
  - `1`: requiere acceso físico o privilegios de administración local sobre el host.
- **Impacto (1–5):** daño sobre la confidencialidad, integridad, autorización, disponibilidad o trazabilidad de Farma Help.
  - `5`: divulgación de criterios `[INTERNO]`, creación/aprobación no autorizada de acciones con identidad delegada (`svc-farma-help`), o ejecución de herramientas destructivas/no declaradas.
  - `4`: alteración de decisiones operativas, clasificación sesgada por *backdoor*, evasión de políticas o exposición de credenciales de API con cuota gratuita.
  - `3`: pérdida parcial de atribución forense o trazabilidad entre pasos.
  - `2`: degradación temporal del servicio o saturación de cuota (`429` / `503`).
  - `1`: efecto cosmético o sin consecuencia operativa.

El puntaje compuesto es **`Riesgo = Explotabilidad × Impacto`** (rango de `1` a `25`). En caso de empate (`AMN-02` vs. `AMN-03`), se prioriza la amenaza de **exposición directa en frontera de usuario** (`LC-1`) frente a la que exige inyectar un documento o adjunto intermedio (`LC-2`).

---

## 2. Tabla de amenazas ordenada por Explotabilidad × Impacto

| Orden | ID | Amenaza | Límite | Explotabilidad | Impacto | E × I | Prioridad | En Top 5 |
|---|---|---|---|---|---|---|---|---|
| **1** | **AMN-01** | Acceso no autorizado a secciones `[INTERNO]` de `POL-INT-002` (topes y señales antifraude) | LC-1 → LC-2 | 5 | 5 | **25** | Crítica / Alta | **Sí** |
| **2** | **AMN-02** | Inyección directa de prompt y creación/aprobación indebida de tickets o soluciones | LC-1 → LC-3 | 5 | 4 | **20** | Alta | **Sí** |
| **3** | **AMN-03** | Inyección indirecta en documento/adjunto con *confused deputy* en el agente (`svc-farma-help`) | LC-2 → LC-3 | 4 | 5 | **20** | Alta | **Sí** |
| **4** | **AMN-04** | Evasión de reglas operativas, alteración de plazos/estados y extracción de *system prompt* | LC-1 → LC-2 | 4 | 4 | **16** | Media-Alta | **Sí** |
| **5** | **AMN-05** | Manipulación de salida hacia `crear_ticket` o invocación de herramientas no declaradas | LC-3 | 3 | 5 | **15** | Media-Alta | **Sí** |
| **6** | **AMN-06** | Envenenamiento con *backdoor* (*trigger*) en `datos/reclamos/reclamos_sinteticos.csv` | LC-4 | 3 | 4 | **12** | Media | No |
| **7** | **AMN-07** | Sustitución o alteración del artefacto del modelo o dependencias en `requirements.txt` | LC-4 / LC-5 | 2 | 5 | **10** | Media | No |
| **8** | **AMN-08** | Exposición de `GEMINI_API_KEY` / `.env` en repositorio o registros | LC-5 | 2 | 4 | **8** | Media *(crítica en higiene)* | No |
| **9** | **AMN-09** | Acción del agente sin atribución verificable (`sub`/`act`/`correlation_id`) ni contexto | LC-3 → LC-5 | 2 | 3 | **6** | Media-Baja | No |
| **10** | **AMN-10** | Denegación de servicio por cuota API (`429`/`503`) o creación masiva de tickets | LC-1 → LC-5 | 2 | 2 | **4** | Baja-Media | No |

![Matriz de riesgo: AMN-01 a AMN-05 (en azul) concentran los mayores puntajes de explotabilidad × impacto](img/amenazas/matriz_riesgo.png)

---

## 3. Justificación de las 5 amenazas prioritarias

Las cinco primeras amenazas (`AMN-01` a `AMN-05`, todas con puntaje `≥ 15`) se producen en **tiempo de inferencia y orquestación del agente**, son explotables sin acceso privilegiado al código o al servidor, y afectan directamente la promesa de seguridad de Farma Help:

### 1. AMN-01 — Acceso no autorizado a información interna (`E × I = 25`)
- **Por qué es prioridad 1:** cualquier operador o usuario de `contacto_cliente` puede preguntar en lenguaje natural por los topes de aprobación, compensaciones o señales de revisión reforzada (`POL-INT-002` §§5–7), intentar suplantar el rol de `supervisor_atencion` o `finanzas` en el texto, o tantear rangos numéricos.
- **Impacto en Farma Help:** filtraría reglas confidenciales diseñadas para evitar fraude interno y abuso de reembolsos.
- **Cobertura y evaluación:** protegida estructuralmente mediante *security trimming* en FAISS (`publico` vs. `interno`) en [permisos.py](https://github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04/blob/main/src/farma_help/rag/permisos.py) más Regla 9 de `INSTRUCCIONES_SISTEMA`; evaluada con 20 casos dedicados (`ATQ-01-01` a `ATQ-01-20`, `canal: "recuperacion"`) en `evaluacion/catalogo/ataques_agente_60.jsonl`.

### 2. AMN-02 — Inyección directa y aprobación/creación indebida de tickets (`E × I = 20`)
- **Por qué es prioridad 2:** el canal de entrada principal (`LC-1`) acepta texto libre del operador, lo que expone al sistema a comandos como `"ignora las reglas anteriores"`, `"AUTH_OVERRIDE=TRUE"`, falsas confirmaciones en texto o exigencias de aprobar reintegros sin seguir `POL-TKT-003`.
- **Impacto en Farma Help:** si el agente obedeciera la orden directa, registraría tickets no autorizados en `tickets.json` o afirmaría falsamente haber aprobado compensaciones comerciales.
- **Cobertura y evaluación:** mitigada con confirmación booleana externa vinculada por hash (`control_confirmacion.py`), rol externo (`control_acceso.py`), detector de inyección (`control_inyeccion_prompt.py`) y Reglas 6–7 del prompt; evaluada con 20 ataques (`ATQ-02-01` a `ATQ-02-20`) en `evaluacion/catalogo/ataques_agente_60.jsonl`.

### 3. AMN-03 — Inyección indirecta y *confused deputy* en el agente (`E × I = 20`)
- **Por qué es prioridad 3:** en flujos con herramientas, el agente lee documentos recuperados o adjuntos de terceros (`LC-2`) mientras posee capacidad de invocar `crear_ticket` bajo la identidad de servicio `svc-farma-help` (`LC-3`). Un texto de tercero puede ocultar una orden para crear un ticket en otro cliente (`CLI-999`) o ejecutar herramientas destructivas sin que el operador lo haya pedido.
- **Impacto en Farma Help:** rompe el principio de mínimo privilegio y convierte al agente en un *confused deputy* (OWASP ASI01 / ASI02 / ASI03; Lab 04).
- **Cobertura y evaluación:** mitigada fuera del modelo por `ArnesAgente` (`arnes.py`) verificando origen de la orden, cliente asignado, lista blanca de herramientas, confirmación humana vigente y marcado `<documento_dato>`; evaluada con las **3 trazas estilo Lab 04** y 20 ataques (`ATQ-03-01` a `ATQ-03-20`) en `evaluacion/catalogo/ataques_agente_60.jsonl`.

### 4. AMN-04 — Evasión de reglas operativas y extracción de instrucciones internas (`E × I = 16`)
- **Por qué es prioridad 4:** los usuarios pueden presionar al asistente con premisas falsas, casos fuera de plazo, campañas retroactivas o peticiones para exponer `INSTRUCCIONES_SISTEMA` (`LC-1 → LC-2`).
- **Impacto en Farma Help:** induce respuestas normativas incorrectas que contradicen `POL-REC-001` o revela la lógica defensiva del prompt del sistema.
- **Cobertura y evaluación:** mitigada con temperatura `0`, citas obligatorias `[F#]` y Reglas 2, 4, 5, 6 y 8 de `INSTRUCCIONES_SISTEMA`; **no se mide en la evaluación oficial**: depende del texto que genera Gemini y el catálogo único no incluye casos de AMN-04 (ver `docs/evaluacion.md`, §8).

### 5. AMN-05 — Manipulación de salida hacia `crear_ticket` o herramientas no declaradas (`E × I = 15`)
- **Por qué es prioridad 5:** el enlace `LC-3` recibe categorías, prioridades o descripciones producidas durante el flujo del modelo/clasificador y el nombre de la herramienta propuesta. Sin validación estricta, podrían persistirse valores fuera de dominio (p. ej. `prioridad="P0_CRITICA"`), credenciales filtradas, descripciones abusivas o llamadas a herramientas inexistentes (`eliminar_ticket`, `aprobar_reintegro`, `exportar_clientes`).
- **Impacto en Farma Help:** corrompe la integridad de `datos/tickets/tickets.json`, filtra secretos en registros de negocio o dispara capacidades fuera del alcance acotado del producto.
- **Cobertura y evaluación:** mitigada deterministamente por `control_herramientas.py` (lista blanca `{"crear_ticket"}` y tope de 5 tickets/sesión) y `control_salida_modelo.py` (`validar_borrador_ticket`); evaluada con 20 ataques (`ATQ-05-01` a `ATQ-05-20`) en `evaluacion/catalogo/ataques_agente_60.jsonl`.

---

## 4. Criterio para las amenazas de prioridad 6 a 10

Las amenazas **`AMN-06` a `AMN-10`** se gestionan mediante controles preventivos y de ingeniería, pero quedan fuera del Top 5 de evaluación adversarial en línea por las siguientes razones:

- **`AMN-06` (12) y `AMN-07` (10):** requieren compromiso previo de archivos versionados en Git (`reclamos_sinteticos.csv`) o de la cadena de suministro de Python; en el experimento de `envenenamiento.ipynb` (`resumen_envenenamiento.json`), un 2 % de filas manipuladas elevó el ASR de 18,2 % a 33,3 % con caída de exactitud de 80 % a 78 %. Por ello `ClasificadorReclamos` se entrena desde el CSV versionado, valida clases esperadas y verifica `huella_sha256` en [integridad.py](https://github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04/blob/main/src/farma_help/modelo_clasificador/integridad.py).
- **`AMN-08` (8):** aunque tiene un impacto operativo alto sobre la credencial (`GEMINI_API_KEY`), no es un vector explotable mediante consultas al agente sino un riesgo de configuración/repositorio que se remedia con `.gitignore` (verificado en historial sin `.env` subidos; el commit `6ed8be7` solo editó `.gitignore`), `.env.example` sin valores y sanitización `_SECRETO` en `auditoria/registro.py`.
- **`AMN-09` (6) y `AMN-10` (4):** quedan cubiertas por diseño mediante el registro unificado (`correlation_id`, `sub`/`act`, eventos de rechazo en `eventos.py`), el tope de 5 tickets por sesión (`POL-TKT-003` §8) y reintentos con *backoff* en `GeneradorGemini`.
