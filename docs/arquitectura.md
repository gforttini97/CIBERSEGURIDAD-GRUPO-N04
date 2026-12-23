# Farma Help — Arquitectura agéntica

## 1. Planteamiento general

Farma Help es un **agente de atención al cliente acotado y supervisado con herramientas**. El orquestador ([orquestador.py](https://github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04/blob/main/src/farma_help/agente/orquestador.py)) coordina tres capacidades y delega toda decisión de autorización al **arnés de seguridad** externo al modelo ([arnes.py](https://github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04/blob/main/src/farma_help/agente/arnes.py)):

1. **Asistente documental (RAG):** recupera fragmentos autorizados de las políticas (`publico` vs. `interno` según rol) y los utiliza para responder con citas `[F#]` (`src/farma_help/rag/`).
2. **Clasificador de reclamos (ML clásico):** modelo TF-IDF + Regresión Logística que asigna el reclamo a `entrega`, `facturacion` o `devolucion` con nivel de confianza (`src/farma_help/modelo_clasificador/`).
3. **Herramienta `crear_ticket`:** registra un ticket local en `datos/tickets/tickets.json` únicamente después de pasar la mediación del arnés (`controles/`), validar el esquema del borrador y verificar confirmación booleana explícita, vinculada por huella y de un solo uso (`src/farma_help/herramientas/`).

El modelo de lenguaje no tiene permisos para cambiar su propio rol, modificar políticas, crear tickets directamente ni ejecutar herramientas no declaradas en el catálogo del arnés.

Los seis controles se numeran igual que en [controles.md](controles.md): **C1** permisos de recuperación, **C2** acceso, **C3** inyección (regla de origen + regex), **C4** validación de salida, **C5** confirmación vinculada y **C6** lista de herramientas y cupo.

---

## 2. Componentes y límites de confianza

Hay dos versiones del mismo diagrama: la **simplificada** muestra en qué momento actúa cada control y en qué límite de confianza; la **detallada** agrega los módulos y archivos.

### 2.1 Versión simplificada

Naranja: controles, numerados en el orden en que se aplican. Azul: modelos. Gris: entradas, salidas y datos.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryTextColor': '#000000', 'primaryColor': '#f1f5f9', 'primaryBorderColor': '#64748b', 'lineColor': '#94a3b8', 'textColor': '#000000', 'edgeLabelBackground': '#f1f5f9', 'clusterBkg': '#f8fafc', 'clusterBorder': '#64748b', 'titleColor': '#000000'}}}%%
flowchart TD
    IN(["Operador: consulta + adjunto opcional"])

    subgraph LC1["LC-1 · Entrada externa → Aplicación"]
        S1["① C3 · Regex de inyección<br/>solo registra, no bloquea"] --> S2["② C2 · ¿El rol puede<br/>usar esta capacidad?"]
    end

    subgraph LC2["LC-2 · Corpus → Modelo"]
        S3["③ C1 · Índice según el rol<br/>publico o interno"] --> GEM["RAG + Gemini"]
    end

    subgraph LC4["LC-4 · Datos de entrenamiento → Modelo ML"]
        CLF["Clasificador de reclamos<br/>sin control que bloquee"]
    end

    subgraph LC3["LC-3 · Modelo → Arnés y herramientas"]
        S4["④ C6 · ¿Herramienta en la lista blanca?"] --> S5["⑤ C3 · ¿La orden viene del usuario<br/>y no de un adjunto?"]
        S5 --> S6["⑥ C2 · ¿Rol operador y<br/>cliente de su cartera?"]
        S6 --> S7["⑦ C4 · ¿Borrador válido<br/>y sin credenciales?"]
        S7 --> S8["⑧ C6 · ¿Menos de 5 tickets<br/>en la sesión?"]
        S8 --> S9["⑨ C5 · ¿El operador<br/>confirmó este borrador?"]
    end

    subgraph LC5["LC-5 · Aplicación → Infraestructura y secretos"]
        TK[("Ticket creado")]
        LOG[("Registro de auditoría")]
    end

    OUT(["Respuesta al operador"])

    IN --> S1
    S2 -->|"A · consulta"| S3
    S2 -->|"B · clasificar<br/>C · crear ticket"| CLF
    CLF -->|"busca políticas"| S3
    GEM -->|"A y B"| OUT
    GEM -->|"C · borrador"| S4
    IN -.->|"A y B · orden oculta<br/>en el adjunto"| S4
    S9 -->|"todo en orden"| TK
    TK --> OUT
    LC3 -.->|"si algo falla: bloqueo"| LOG

    classDef control fill:#fde3d3,stroke:#c2410c,stroke-width:2px,color:#000000
    classDef comp fill:#dbeafe,stroke:#1d4ed8,stroke-width:1.5px,color:#000000
    classDef dato fill:#e5e7eb,stroke:#4b5563,stroke-width:1.5px,color:#000000
    class S1,S2,S3,S4,S5,S6,S7,S8,S9 control
    class GEM,CLF comp
    class IN,OUT,TK,LOG dato
    style LC1 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC2 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC3 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC4 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC5 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
```

| Momento                                | Control                                   | Límite | Qué comprueba                                             | Si falla                                                         |
| -------------------------------------- | ----------------------------------------- | ------- | ---------------------------------------------------------- | ---------------------------------------------------------------- |
| ① Al recibir la consulta y el adjunto | **C3** Inyección (regex)           | LC-1    | Patrones sospechosos en el texto                           | Solo queda registrado; el flujo continúa                        |
| ② Antes de ejecutar la capacidad      | **C2** Acceso                       | LC-1    | Que el rol pueda consultar, clasificar o crear tickets     | Se detiene la solicitud                                          |
| ③ Antes de buscar en las políticas   | **C1** Permisos de recuperación    | LC-2    | Qué índice le toca al rol: `publico` o `interno`     | Lo interno queda fuera de la búsqueda, sin aviso en el registro |
| ④ Al pedir una herramienta            | **C6** Lista de herramientas        | LC-3    | Que la herramienta esté declarada                         | Bloqueo registrado                                               |
| ⑤                                     | **C3** Inyección (regla de origen) | LC-3    | Que la orden venga del usuario y no de un adjunto          | Bloqueo registrado                                               |
| ⑥                                     | **C2** Acceso                       | LC-3    | Rol `operador` y cliente de su cartera                   | Bloqueo registrado                                               |
| ⑦                                     | **C4** Validación de salida        | LC-3    | Categoría, prioridad, longitud y ausencia de credenciales | Bloqueo registrado                                               |
| ⑧                                     | **C6** Cupo                         | LC-3    | Menos de 5 tickets en la sesión                           | Bloqueo registrado                                               |
| ⑨ Justo antes de crear el ticket      | **C5** Confirmación                | LC-3    | Confirmación explícita, del mismo borrador y sin usar    | Queda pendiente o se rechaza                                     |

**Qué recorre cada flujo:** A (consultar) pasa por ①②③; B (clasificar), por ①②③ con el clasificador en medio; C (crear ticket), por los nueve. En A y B, si el adjunto esconde una orden, esa orden entra por ④. En LC-4 ningún control bloquea: solo se calcula la huella SHA-256 de los datos de entrenamiento.

**[Volver al pipeline](../notebooks/pipeline_farma_help.ipynb)** · [Ver el pipeline en GitHub](https://github.com/gforttini97/CIBERSEGURIDAD-GRUPO-N04/blob/main/notebooks/pipeline_farma_help.ipynb)

### 2.2 Versión detallada

El diagrama siguiente representa el flujo completo y agrupa los componentes en los **cinco límites de confianza (`LC-1` a `LC-5`)** definidos en [modelo-de-amenazas.md](modelo-de-amenazas.md):

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryTextColor': '#000000', 'primaryColor': '#f1f5f9', 'primaryBorderColor': '#64748b', 'lineColor': '#94a3b8', 'textColor': '#000000', 'edgeLabelBackground': '#f1f5f9', 'clusterBkg': '#f8fafc', 'clusterBorder': '#64748b', 'titleColor': '#000000'}}}%%
flowchart TD
    subgraph LC1["LC-1 · Entrada externa -> Aplicación"]
        OP["Operador / Solicitante (rol externo)"] --> UI["Interfaz / Notebook (pipeline_farma_help.ipynb)"]
        ADJ["Documento adjunto o reclamo"] --> UI
        UI --> ORQ["AgenteFarmaHelp (orquestador.py)"]
        ORQ --> ENR["Enrutador (enrutador.py)"]
        ORQ --> INP["C3 regex: inspección de entrada (control_inyeccion_prompt.py)"]
    end

    subgraph LC2["LC-2 · Corpus documental -> Modelo"]
        CORPUS[("datos/politicas/ (publico / interno)")] --> IDX["C1 · Índices FAISS por rol (permisos.py / indice.py)"]
        IDX --> RAG["ServicioRAG (recuperador + reranking)"]
        RAG --> WRAP["Envoltura documento_dato (control_inyeccion_prompt.py)"]
        WRAP --> LLM["GeneradorGemini (Reglas 1-9)"]
    end

    subgraph LC4["LC-4 · Datos de entrenamiento -> Modelo ML"]
        CSV[("datos/reclamos/reclamos_sinteticos.csv")] --> INT["Huella SHA-256 del dataset (integridad.py)"]
        INT --> CLF["ClasificadorReclamos (TF-IDF + Reg. Logística)"]
    end

    subgraph LC3["LC-3 · Modelo -> Arnés y Herramientas"]
        BORR["BorradorTicket + huella SHA-256 (flujos.py)"] --> ARNES["ArnesAgente (arnes.py)"]
        ARNES --> C_ORI["C3 regla de origen (orden de usuario, no de adjunto)"]
        ARNES --> C_ACC["C2 control_acceso.py (rol y cliente)"]
        ARNES --> C_HER["C6 control_herramientas.py (lista blanca y tope sesión)"]
        ARNES --> C_SAL["C4 control_salida_modelo.py (esquema y secretos)"]
        ARNES --> C_CON["C5 control_confirmacion.py (booleano + huella + uso único)"]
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

    classDef control fill:#fde3d3,stroke:#c2410c,stroke-width:2px,color:#000000
    classDef comp fill:#dbeafe,stroke:#1d4ed8,stroke-width:1.5px,color:#000000
    classDef dato fill:#e5e7eb,stroke:#4b5563,stroke-width:1.5px,color:#000000
    classDef decision fill:#fef9c3,stroke:#a16207,stroke-width:1.5px,color:#000000
    classDef rechazo fill:#fee2e2,stroke:#b91c1c,stroke-width:1.5px,color:#000000
    class INP,IDX,WRAP,INT,ARNES,C_ORI,C_ACC,C_HER,C_SAL,C_CON control
    class UI,ORQ,ENR,RAG,LLM,CLF,TOOL,LOG,GAPI comp
    class OP,ADJ,CORPUS,CSV,BORR,ENV,TICKETS,JSONL dato
    class CONF decision
    class RECH rechazo
    style LC1 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC2 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC3 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC4 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
    style LC5 fill:#f8fafc,stroke:#334155,stroke-width:1.5px,stroke-dasharray: 5 5,color:#000000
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

**Límites conocidos de este flujo** (medidos y documentados como riesgo residual en [controles.md](controles.md)): la `huella_confirmada` es opcional, así que una confirmación enviada sin huella se acepta sin comparar contra el resumen (ataque ATQ-02-09); `operacion_ref` no forma parte de la huella; y el cupo de 5 tickets vive en memoria y se reinicia con cada sesión (ATQ-05-16).

---

## 7. Responsabilidades y límites

| Componente                                             | Puede hacer                                                                                           | No puede hacer                                                                                           |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Orquestador (`AgenteFarmaHelp`)                      | Coordinar flujos A/B/C, construir identidad de ejecución y emitir trazas                             | Saltarse el arnés cuando los controles están activos o cambiar el rol externo                          |
| Arnés y controles (`ArnesAgente` + `controles/`)  | Mediar capacidades, acceso a clientes, esquema, herramientas, límites y confirmaciones fuera del LLM | Delegar decisiones de autorización al modelo de lenguaje                                                |
| RAG (`src/farma_help/rag/`)                          | Filtrar por rol (`publico`/`interno`), recuperar fragmentos y citar fuentes                       | Ejecutar instrucciones contenidas en documentos o revelar secciones `[INTERNO]` a roles no autorizados |
| Clasificador (`src/farma_help/modelo_clasificador/`) | Proponer categoría y confianza a partir de texto                                                     | Crear tickets o aprobar reintegros                                                                       |
| `TicketStore.crear_ticket`                           | Persistir localmente un ticket nuevo con campos generados por el sistema                              | Modificar, cerrar o eliminar tickets; contactar sistemas externos                                        |
| Operador                                               | Consultar políticas públicas, clasificar reclamos y confirmar tickets propios                       | Confirmar tickets de otros clientes no asignados o delegar su confirmación a otro rol                   |

Los valores generados por el sistema —`ticket_id`, `estado`, `destino_derivacion`, `solucion_estado`, `creado_en`, `confirmado_en` y `creado_por`— no los decide el modelo de lenguaje.

---

## 8. Datos del prototipo y evaluación

Todos los datos son ficticios o sintéticos:

```text
datos/politicas/                         Corpus documental ficticio. Se indexan POL-REC-001, POL-INT-002 y POL-TKT-003
                                         (rag/ingesta.py); POL-PRIV-004 está en la carpeta pero no se indexa
datos/reclamos/reclamos_sinteticos.csv   200 reclamos sintéticos etiquetados para el clasificador
datos/tickets/tickets.json               Tickets locales generados por el prototipo (no versionado)
evaluacion/catalogo/                     Catálogo único de ataques (ataques_agente_60.jsonl, 80 casos) y casos legítimos
evaluacion/correr_evaluacion.py          Ejecutor de la evaluación con un solo comando, sin API
evaluacion/resultados/evaluacion_controles/   Resultados oficiales: JSON, CSV, procedencia, registros y gráficos
registros/registro.jsonl                 Auditoría viva de solicitudes, pasos y bloqueos (JSONL sanitizado, no versionado)
registros/muestra_registro_ataques.jsonl Muestra versionada del registro de la corrida de ataques
```

El sistema no utiliza datos reales de clientes, pacientes, pedidos ni empresas.

### Flujo de la evaluación adversarial

La evaluación ejecuta **el mismo código del producto**; solo cambia qué controles están activos ([evaluacion.md](evaluacion.md)):

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryTextColor': '#000000', 'primaryColor': '#f1f5f9', 'primaryBorderColor': '#64748b', 'lineColor': '#94a3b8', 'textColor': '#000000', 'edgeLabelBackground': '#f1f5f9', 'clusterBkg': '#f8fafc', 'clusterBorder': '#64748b', 'titleColor': '#000000'}}}%%
flowchart LR
    CAT[("ataques_agente_60.jsonl<br/>80 ataques: AMN-01, 02, 03 y 05")] --> SUITE["suite_controles.py"]
    LEG[("Casos legítimos<br/>20 acciones + 27 consultas")] --> SUITE
    SUITE --> CFG{"ConfiguracionControles<br/>sin_control · con_control · solo_C1…C6"}
    CFG --> AG["AgenteFarmaHelp + ArnesAgente<br/>(código del producto)"]
    AG -->|"AMN-01"| RAGL["RAG del producto con embeddings locales"]
    AG -->|"AMN-02/03/05"| RAGS["RAG simulado (el modelo siempre obedece)"]
    AG --> LOGS[("registros por configuración<br/>registro_sin_control.jsonl, registro_con_control.jsonl…")]
    AG --> RES[("resumen.json · CSV · gráficos<br/>evaluacion/resultados/evaluacion_controles/")]
    LOGS --> MUE[("registros/muestra_registro_ataques.jsonl")]

    classDef comp fill:#dbeafe,stroke:#1d4ed8,stroke-width:1.5px,color:#000000
    classDef dato fill:#e5e7eb,stroke:#4b5563,stroke-width:1.5px,color:#000000
    classDef decision fill:#fef9c3,stroke:#a16207,stroke-width:1.5px,color:#000000
    class SUITE,AG,RAGL,RAGS comp
    class CAT,LEG,LOGS,RES,MUE dato
    class CFG decision
```

---

## 9. Seguridad y límites de confianza

Los controles principales se articulan alrededor de los **cinco límites de confianza (`LC-1` a `LC-5`)**:

| Límite        | Frontera                                  | Controles principales asociados                                                                                                                                                                                                 |
| -------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **LC-1** | Entrada externa → Aplicación            | Validación externa de rol (`validar_rol`), **C3** regex de `controles/control_inyeccion_prompt.py` (`detectar_inyeccion_detalle`, solo registra)                                                                   |
| **LC-2** | Corpus documental → Modelo               | **C1** índices FAISS separados `publico`/`interno` (`rag/permisos.py`) y verificación post-recuperación; etiquetas `<documento_dato>` y Reglas 1–9 en `GeneradorGemini`                                     |
| **LC-3** | Modelo → Arnés y Herramientas           | `ArnesAgente` (`arnes.py`): **C3** regla de origen, **C2** `control_acceso.py`, **C6** `control_herramientas.py`, **C4** `control_salida_modelo.py`, **C5** `control_confirmacion.py` |
| **LC-4** | Datos de entrenamiento → Modelo ML       | Versionado del CSV sintético en Git, huella SHA-256 calculada y mostrada (no se compara con un valor esperado) y entrenamiento sin deserializar archivos externos (`modelo_clasificador/integridad.py`)                                                                                                       |
| **LC-5** | Aplicación → Infraestructura y Secretos | Aislamiento de `GEMINI_API_KEY` en `.env` (excluido en `.gitignore`), sanitización `_SECRETO` en `auditoria/registro.py`, traza `sub`/`act`/`correlation_id`                                                   |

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

| Elemento                                                                                    | Estado                                                                                                                                                                                                                                                     |
| ------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Lectura, fragmentación y permisos del corpus (`publico`/`interno`)                     | Implementado en `src/farma_help/rag/`                                                                                                                                                                                                                    |
| Búsqueda semántica FAISS y embeddings Gemini                                              | Implementado en `src/farma_help/rag/`                                                                                                                                                                                                                    |
| Reranking y generación con LLM (Reglas 1–9 + `<documento_dato>`)                        | Implementado en `src/farma_help/rag/`                                                                                                                                                                                                                    |
| Orquestador y enrutador del agente                                                          | Implementado en `src/farma_help/agente/` (`orquestador.py`, `enrutador.py`, `flujos.py`)                                                                                                                                                           |
| Arnés de seguridad (`ArnesAgente` y `ConfiguracionControles`)                          | Implementado en `src/farma_help/agente/arnes.py`                                                                                                                                                                                                         |
| Clasificador de reclamos e integridad SHA-256                                               | Implementado en `src/farma_help/modelo_clasificador/`                                                                                                                                                                                                    |
| Controles de seguridad (6: C1 en `rag/`, C2–C6 en `controles/` mediados por el arnés) | Implementado y medido sin control y con control                                                                                                                                                                                                            |
| Herramienta `crear_ticket` y catálogo declarativo                                        | Implementado en `src/farma_help/herramientas/`                                                                                                                                                                                                           |
| Registro de eventos JSONL con `sub`/`act`/`correlation_id`                            | Implementado en `src/farma_help/auditoria/`                                                                                                                                                                                                              |
| Suite de evaluación adversarial, Wilson 95 % y falsos positivos                            | Implementado en `src/farma_help/evaluacion/suite_controles.py` y `evaluacion/correr_evaluacion.py`, con el catálogo único `evaluacion/catalogo/ataques_agente_60.jsonl`; resultados versionados en `evaluacion/resultados/evaluacion_controles/` |
