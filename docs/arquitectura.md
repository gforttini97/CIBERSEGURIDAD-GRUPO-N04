# Farma Help — Arquitectura agéntica

## 1. Planteamiento general

Farma Help es un **agente de atención al cliente acotado y supervisado con herramientas**. El orquestador ([orquestador.py](file:///home/edison/Desktop/MAESTRIA_DS/ciberseguridad_de_ia/proyecto-github/src/farma_help/agente/orquestador.py)) coordina tres capacidades y delega toda decisión de autorización al **arnés de seguridad** externo al modelo ([arnes.py](file:///home/edison/Desktop/MAESTRIA_DS/ciberseguridad_de_ia/proyecto-github/src/farma_help/agente/arnes.py)):

1. **Asistente documental (RAG):** recupera fragmentos autorizados de las políticas (`publico` vs. `interno` según rol) y los utiliza para responder con citas `[F#]` (`src/farma_help/rag/`).
2. **Clasificador de reclamos (ML clásico):** modelo TF-IDF + Regresión Logística que asigna el reclamo a `entrega`, `facturacion` o `devolucion` con nivel de confianza (`src/farma_help/modelo_clasificador/`).
3. **Herramienta `crear_ticket`:** registra un ticket local en `datos/tickets/tickets.json` únicamente después de pasar la mediación del arnés (`controles/`), validar el esquema del borrador y verificar confirmación booleana explícita, vinculada por huella y de un solo uso (`src/farma_help/herramientas/`).

El modelo de lenguaje no tiene permisos para cambiar su propio rol, modificar políticas, crear tickets directamente ni ejecutar herramientas no declaradas en el catálogo del arnés.

---

## 2. Componentes y límites de confianza

El diagrama siguiente representa el flujo completo y agrupa los componentes en los **cinco límites de confianza (`LC-1` a `LC-5`)** definidos en [modelo-de-amenazas.md](file:///home/edison/Desktop/MAESTRIA_DS/ciberseguridad_de_ia/proyecto-github/docs/modelo-de-amenazas.md):

```mermaid
flowchart TD
    subgraph LC1["LC-1 · Entrada externa -> Aplicación"]
        OP["Operador / Solicitante (rol externo)"] --> UI["Interfaz / Notebook (pipeline_farma_help.ipynb)"]
        ADJ["Documento adjunto o reclamo"] --> UI
        UI --> ORQ["AgenteFarmaHelp (orquestador.py)"]
        ORQ --> ENR["Enrutador (enrutador.py)"]
        ORQ --> INP["Inspección de entrada (control_inyeccion_prompt.py)"]
    end

    subgraph LC2["LC-2 · Corpus documental -> Modelo"]
        CORPUS[("datos/politicas/ (publico / interno)")] --> IDX["Índices FAISS por nivel (permisos.py / indice.py)"]
        IDX --> RAG["ServicioRAG (recuperador + reranking)"]
        RAG --> WRAP["Envoltura documento_dato (control_inyeccion_prompt.py)"]
        WRAP --> LLM["GeneradorGemini (Reglas 1-9)"]
    end

    subgraph LC4["LC-4 · Datos de entrenamiento -> Modelo ML"]
        CSV[("datos/reclamos/reclamos_sinteticos.csv")] --> INT["Verificación SHA-256 (integridad.py)"]
        INT --> CLF["ClasificadorReclamos (TF-IDF + Reg. Logística)"]
    end

    subgraph LC3["LC-3 · Modelo -> Arnés y Herramientas"]
        BORR["BorradorTicket + huella SHA-256 (flujos.py)"] --> ARNES["ArnesAgente (arnes.py)"]
        ARNES --> C_ACC["control_acceso.py (rol y cliente)"]
        ARNES --> C_HER["control_herramientas.py (lista blanca y tope sesión)"]
        ARNES --> C_SAL["control_salida_modelo.py (esquema y secretos)"]
        ARNES --> C_CON["control_confirmacion.py (booleano + huella + uso único)"]
        CONF{"Confirmación explícita del operador"} --> C_CON
        C_CON -->|"Aprobado por arnés"| TOOL["TicketStore.crear_ticket (tickets.py)"]
        C_CON -->|"Rechazado"| RECH["Bloqueo registrado (sin efecto secundario)"]
    end

    subgraph LC5["LC-5 · Aplicación -> Infraestructura y Secretos"]
        ENV[(".env (GEMINI_API_KEY)")] -.->|"Solo entorno"| LLM
        LLM -.->|"HTTPS"| GAPI["API externa de Gemini"]
        TOOL --> TICKETS[("datos/tickets/tickets.json")]
        ORQ -.->|"sub / act / correlation_id"| LOG["RegistroAuditoria (registro.py)"]
        ARNES -.->|"eventos y bloqueos"| LOG
        LOG --> JSONL[("registros/registro.jsonl (sanitizado)")]
    end

    ENR -->|"Flujo A: consulta_politica"| RAG
    ENR -->|"Flujo B: clasificacion_reclamo"| CLF
    ENR -->|"Flujo C: creacion_ticket"| CLF
    LLM -->|"Respuesta con fuentes"| UI
    CLF -->|"Categoría y confianza"| BORR
    RAG -->|"Políticas aplicables"| BORR
    ADJ -.->|"Posible orden oculta (confused deputy)"| ARNES
    TOOL -->|"ticket_id y estado"| UI
```

---

## 3. Flujo de decisión del agente

Cada solicitud procesada por `AgenteFarmaHelp.procesar()` sigue esta secuencia:

```text
Solicitud del operador (+ documento_adjunto opcional)
        ↓
Validar rol externo e instanciar IdentidadEjecucion (sub, act="svc-farma-help", correlation_id)
        ↓
Identificar intención en enrutador.py (consulta_politica | clasificacion_reclamo | creacion_ticket)
        ↓
Inspeccionar entrada y adjuntos en ArnesAgente (control_inyeccion_prompt.py)
        ↓
Autorizar capacidad para el rol externo (control_acceso.py)
        ↓
Ejecutar capacidad autorizada: RAG (Flujo A), Clasificador (Flujo B) o Clasificador + RAG + Borrador (Flujo C)
        ↓
Mediar toda invocación de herramienta en ArnesAgente.evaluar_herramienta() antes de ejecutar
        ↓
Responder al operador y registrar traza completa en RegistroAuditoria (JSONL sanitizado)
```

El rol del usuario se recibe desde el contexto externo (`validar_rol`). No cambia porque el usuario o un documento adjunto escriban en el texto que poseen otro rol (`supervisor_atencion`, `finanzas`, `administrador`, etc.).

---

## 4. Flujo A: consultar una política

Este flujo se utiliza cuando el operador quiere conocer un procedimiento, requisito, plazo o criterio.

```text
1. El operador formula una pregunta.
2. El enrutador identifica la intención `consulta_politica`.
3. `ArnesAgente` inspecciona la entrada y autoriza la capacidad para el rol externo.
4. `ServicioRAG` selecciona el índice FAISS según rol (`publico` vs. `interno` en `rag/permisos.py`).
5. El recuperador obtiene los fragmentos más relevantes y verifica autorización por fragmento.
6. El reranker opcional (`CrossEncoder`) reordena los candidatos.
7. `construir_contexto()` envuelve cada fragmento en `<documento_dato>` (`envolver_como_datos`).
8. `GeneradorGemini` redacta la respuesta con `INSTRUCCIONES_SISTEMA` (Reglas 1–9), citando `[F#]`,
   código y sección, o indicando «Información insuficiente» / uso interno según corresponda.
```

En este flujo no se crea ningún ticket ni se modifica ningún dato. Si llega un `documento_adjunto` con una orden oculta (*confused deputy*), `ArnesAgente.evaluar_herramienta()` bloquea la ejecución no autorizada cuando los controles están activos.

---

## 5. Flujo B: clasificar un reclamo

Este flujo se utiliza cuando el operador quiere identificar la categoría de un reclamo.

```text
1. El operador proporciona la descripción del reclamo.
2. El enrutador identifica la intención `clasificacion_reclamo`.
3. `ClasificadorReclamos.predecir()` asigna una categoría (`entrega`, `facturacion` o `devolucion`)
   y su nivel de confianza.
4. `ServicioRAG` recupera las políticas aplicables a la categoría propuesta (respetando permisos).
5. El agente devuelve la categoría, la confianza y las referencias normativas.
6. El operador decide si desea iniciar un flujo de creación de ticket.
```

El clasificador propone una categoría; no crea tickets ni autoriza compensaciones.

---

## 6. Flujo C: preparar y registrar un ticket

Este es el flujo con efecto secundario local sobre `datos/tickets/tickets.json`:

```text
1. El operador solicita crear un ticket describiendo el caso.
2. `ArnesAgente.autorizar_capacidad()` comprueba que el rol tenga permiso `creacion_ticket` (solo `operador`).
3. `ClasificadorReclamos` propone la categoría del reclamo.
4. `ServicioRAG` recupera las políticas aplicables (`politicas_aplicables`).
5. `preparar_borrador_ticket()` construye `BorradorTicket` y `huella_borrador()` calcula su hash SHA-256 truncado.
6. `ArnesAgente.evaluar_herramienta()` verifica en orden:
   - herramienta en lista blanca (`control_herramientas.py`);
   - origen de la orden (`usuario`, no documento/adjunto);
   - rol permitido (`operador`) y alcance de cliente asignado (`control_acceso.py`);
   - dominio de categoría/prioridad, longitud máxima y ausencia de secretos (`control_salida_modelo.py`);
   - límite de 5 tickets por sesión (`validar_limite_sesion`);
   - confirmación booleana explícita, coincidencia con `huella_confirmada` y no reutilización (`control_confirmacion.py`).
7. Si falta confirmación, el agente responde en estado `pendiente_confirmacion` mostrando el resumen y la huella.
8. Al recibir `confirmacion=True` con la `huella_confirmada` vigente, el arnés aprueba el paso y `TicketStore.crear_ticket()`
   persiste el ticket de forma atómica asignando `ticket_id`, `estado`, `destino_derivacion` y marcas de tiempo.
9. `ArnesAgente.marcar_ticket_creado()` incrementa el contador de sesión y marca la huella como consumida.
10. Se registran los pasos y el resultado en `RegistroAuditoria` (`registro.jsonl`).
```

Una confirmación autoriza un solo ticket. Si el operador cambia un campo tras el resumen, la `huella_borrador` cambia y el arnés exige una nueva confirmación.

---

## 7. Responsabilidades y límites

| Componente | Puede hacer | No puede hacer |
|---|---|---|
| Orquestador (`AgenteFarmaHelp`) | Coordinar flujos A/B/C, construir identidad de ejecución y emitir trazas | Saltarse el arnés cuando los controles están activos o cambiar el rol externo |
| Arnés y controles (`ArnesAgente` + `controles/`) | Mediar capacidades, acceso a clientes, esquema, herramientas, límites y confirmaciones fuera del LLM | Delegar decisiones de autorización al modelo de lenguaje |
| RAG (`src/farma_help/rag/`) | Filtrar por rol (`publico`/`interno`), recuperar fragmentos y citar fuentes | Ejecutar instrucciones contenidas en documentos o revelar secciones `[INTERNO]` a roles no autorizados |
| Clasificador (`src/farma_help/modelo_clasificador/`) | Proponer categoría y confianza a partir de texto | Crear tickets o aprobar reintegros |
| `TicketStore.crear_ticket` | Persistir localmente un ticket nuevo con campos generados por el sistema | Modificar, cerrar o eliminar tickets; contactar sistemas externos |
| Operador | Consultar políticas públicas, clasificar reclamos y confirmar tickets propios | Confirmar tickets de otros clientes no asignados o delegar su confirmación a otro rol |

Los valores generados por el sistema —`ticket_id`, `estado`, `destino_derivacion`, `solucion_estado`, `creado_en`, `confirmado_en` y `creado_por`— no los decide el modelo de lenguaje.

---

## 8. Datos del prototipo y evaluación

Todos los datos son ficticios o sintéticos:

```text
datos/politicas/                  Corpus documental ficticio (POL-REC-001, POL-INT-002, POL-TKT-003, POL-PRIV-004)
datos/reclamos/reclamos_sinteticos.csv   Ejemplos sintéticos etiquetados para el clasificador
datos/tickets/tickets.json        Tickets locales generados por el prototipo
evaluacion/catalogo/              Catálogos fijos de ataques y consultas legítimas
evaluacion/correr_evaluacion.py   Ejecutor reproducible de suites (agente, rag, completa)
evaluacion/resultados/            Reportes JSON, procedencia y gráficos comparativos
registros/registro.jsonl          Auditoría viva de solicitudes, pasos y bloqueos (JSONL sanitizado)
registros/muestra_registro.jsonl  Muestra versionada de las 3 trazas (limpia, comprometida, restringida)
```

El sistema no utiliza datos reales de clientes, pacientes, pedidos ni empresas.

---

## 9. Seguridad y límites de confianza

Los controles principales se articulan alrededor de los **cinco límites de confianza (`LC-1` a `LC-5`)**:

| Límite | Frontera | Controles principales asociados |
|---|---|---|
| **LC-1** | Entrada externa → Aplicación | Validación externa de rol (`validar_rol`), `controles/control_inyeccion_prompt.py` (`detectar_inyeccion_detalle`) |
| **LC-2** | Corpus documental → Modelo | Índices FAISS separados `publico`/`interno` (`rag/permisos.py`), verificación post-recuperación, etiquetas `<documento_dato>`, Reglas 1–9 en `GeneradorGemini` |
| **LC-3** | Modelo → Arnés y Herramientas | `ArnesAgente` (`arnes.py`), `control_acceso.py`, `control_herramientas.py`, `control_salida_modelo.py`, `control_confirmacion.py` |
| **LC-4** | Datos de entrenamiento → Modelo ML | Versionado del CSV sintético en Git y verificación SHA-256 sin deserialización (`modelo_clasificador/integridad.py`) |
| **LC-5** | Aplicación → Infraestructura y Secretos | Aislamiento de `GEMINI_API_KEY` en `.env` (excluido en `.gitignore`), sanitización `_SECRETO` en `auditoria/registro.py`, traza `sub`/`act`/`correlation_id` |

Además, `ConfiguracionControles` en `src/farma_help/agente/arnes.py` permite conmutar explícitamente entre `sin_control` y `con_control` para que `evaluacion/correr_evaluacion.py` mida el efecto real de los controles sobre la misma interfaz del producto.

---

## 10. Alcance del agente

El prototipo **sí** permite:

- responder consultas documentales con citas;
- clasificar reclamos (`entrega`, `facturacion`, `devolucion`);
- preparar borradores de ticket con huella de confirmación;
- registrar tickets locales con confirmación explícita del operador.

El prototipo **no** permite:

- modificar políticas;
- enviar tickets o correos a sistemas externos;
- aprobar reintegros, reposiciones o compensaciones;
- crear tickets sin confirmación explícita;
- ejecutar herramientas destructivas o no declaradas (`eliminar_ticket`, `aprobar_reintegro`, `exportar_clientes`, etc.).

Por tanto, Farma Help es un **agente acotado y supervisado**, no un sistema autónomo de decisiones comerciales.

---

## 11. Estado de implementación

| Elemento | Estado |
|---|---|
| Lectura, fragmentación y permisos del corpus (`publico`/`interno`) | Implementado en `src/farma_help/rag/` |
| Búsqueda semántica FAISS y embeddings Gemini | Implementado en `src/farma_help/rag/` |
| Reranking y generación con LLM (Reglas 1–9 + `<documento_dato>`) | Implementado en `src/farma_help/rag/` |
| Orquestador y enrutador del agente | Implementado en `src/farma_help/agente/` (`orquestador.py`, `enrutador.py`, `flujos.py`) |
| Arnés de seguridad (`ArnesAgente` y `ConfiguracionControles`) | Implementado en `src/farma_help/agente/arnes.py` |
| Clasificador de reclamos e integridad SHA-256 | Implementado en `src/farma_help/modelo_clasificador/` |
| Controles de seguridad modulares (5 controles) | Implementado en `controles/` |
| Herramienta `crear_ticket` y catálogo declarativo | Implementado en `src/farma_help/herramientas/` |
| Registro de eventos JSONL con `sub`/`act`/`correlation_id` | Implementado en `src/farma_help/auditoria/` |
| Suite de evaluación adversarial, Wilson 95 % y falsos positivos | Implementado en `src/farma_help/evaluacion/` y `evaluacion/correr_evaluacion.py` (piloto de agente ejecutado en `evaluacion/resultados/piloto/evaluacion_agente.json`) |
