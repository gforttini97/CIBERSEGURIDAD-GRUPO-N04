# Farma Help — Clasificación regulatoria

Este documento clasifica el nivel de riesgo de Farma Help bajo la **normativa peruana** y bajo el **reglamento europeo de inteligencia artificial**, y explica **dónde divergen**. Es un análisis académico sobre un prototipo con datos sintéticos, no una opinión legal.

## 1. Resultado en una tabla

| | Perú | Unión Europea |
|---|---|---|
| **Norma** | Ley N.° 31814 y su Reglamento, aprobado por el **DS N.° 115-2025-PCM**; Ley N.° 29733 de Protección de Datos Personales | **Reglamento (UE) 2024/1689** (Ley de IA), modificado por el Digital Omnibus, **Reglamento (UE) 2026/1744** |
| **Nivel de riesgo de Farma Help** | **Riesgo aceptable** (art. 22.2) | **Riesgo limitado**: no es de alto riesgo; tiene obligaciones de transparencia (art. 50) |
| **Por qué no es de riesgo alto** | No está en los usos indebidos (art. 23) ni en la lista de riesgo alto (art. 24.1): no gestiona activos críticos, no decide el acceso a servicios de salud ni trata datos clínicos | No está en el anexo III ni es componente de seguridad de un producto del anexo I |
| **Obligaciones que sí aplican** | Políticas de seguridad, privacidad, transparencia y explicabilidad, y capacitación interna (art. 31.2 y 31.3); conducta ética (art. 27); protección de datos personales (art. 26 y Ley 29733) | Alfabetización en IA del personal (art. 4); informar a las personas que interactúan con una IA (art. 50.1) |
| **Qué podría cambiar la clasificación** | Usarlo para **decidir el acceso a medicamentos o priorizar entregas críticas**: podría caer en el art. 24.1 a), h) o j) | Casi nada dentro de la distribución farmacéutica: el anexo III no incluye la gestión comercial ni la logística de salud |

---

## 2. Qué hace el sistema, en lo que importa para clasificarlo

La clasificación depende del **uso previsto**, no de la tecnología. Estos son los rasgos de Farma Help que deciden su nivel de riesgo (ver [ficha](ficha.md) y [arquitectura](arquitectura.md)):

- **Usuarios:** operadores internos de atención al cliente de una distribuidora farmacéutica ficticia. No lo usan pacientes ni el público.
- **Qué hace:** responde preguntas sobre políticas internas con citas, propone una categoría para un reclamo (entrega, facturación o devolución) y prepara un borrador de ticket.
- **Qué decide:** nada de forma autónoma. El clasificador **propone** una categoría; el ticket solo se crea si el operador lo **confirma**. El sistema no aprueba reintegros, reposiciones ni compensaciones, y no contacta sistemas externos.
- **Datos:** el prototipo usa solo datos sintéticos. En un despliegue real trataría datos de clientes empresariales (farmacias, boticas) y de sus contactos: nombres, teléfonos y, en algunos reclamos, números de DNI. **No trata datos clínicos ni de pacientes.**
- **Modelo externo:** las respuestas las genera Gemini (Google) a través de su API. Google es el proveedor del modelo de uso general; el grupo es quien desarrolla y opera el sistema.

---

## 3. Perú: Ley 31814 y DS N.° 115-2025-PCM

### 3.1 El marco

El Reglamento de la Ley 31814 se publicó en *El Peruano* el **9 de setiembre de 2025** y entró en vigencia **90 días hábiles después** (disposición complementaria final única). Clasifica los sistemas de IA en tres niveles (art. 22):

| Nivel | Qué es | Consecuencia |
|---|---|---|
| **Uso indebido** (art. 22.1 a y art. 23) | Usos que afectan derechos fundamentales «de manera irreversible, significativa y negativa»: manipulación, vigilancia masiva, inferir datos sensibles a partir de biometría, identificación biométrica en tiempo real en espacios públicos, predecir delitos por perfiles, armas letales autónomas sin supervisión humana | Prohibido |
| **Riesgo alto** (art. 22.1 b y art. 24) | Usos que ponen en riesgo la vida, la dignidad, la libertad o la seguridad física | Permitido con condiciones y controles |
| **Riesgo aceptable** (art. 22.2) | Todo lo demás | Debe cumplir el Reglamento y la Ley |

La autoridad es la **Secretaría de Gobierno y Transformación Digital (SGTD)** de la PCM (art. 8, 9.1 y 35).

### 3.2 Por qué Farma Help es de riesgo aceptable

**No es uso indebido.** No manipula, no vigila, no usa biometría y no perfila personas.

**No está en la lista de riesgo alto.** Revisamos cada supuesto del art. 24.1 que podría acercarse a un producto del sector salud:

| Art. 24.1 | Supuesto | ¿Aplica a Farma Help? |
|---|---|---|
| a) | Gestionar **activos críticos nacionales** que soportan servicios esenciales, entre ellos la salud | **No.** No controla el almacén, la cadena de frío ni el transporte. Registra reclamos sobre ellos y los deriva a personas. |
| e) | Contratación, evaluación o despido de trabajadores | No. |
| f) | Acceso a programas sociales | No. |
| g) | Evaluación crediticia de personas | No. No evalúa la solvencia de los clientes. |
| h) | **Determinar el acceso a servicios de salud** y complementarios que afectan la vida y el bienestar | **No, con matiz.** No decide si una farmacia recibe un medicamento. Un reclamo por ruptura de cadena de frío se registra como P1 y se **deriva a Calidad**, que decide. |
| i) | Tamizaje, diagnóstico o pronóstico de salud, triaje, historias clínicas | No. No trata datos de pacientes. |
| j) | Cualquier uso con riesgo para la vida, la seguridad o los derechos, con alta probabilidad de discriminación o difícil supervisión humana | No. Cada acción con efecto pasa por una confirmación humana. |

**Conclusión: riesgo aceptable (art. 22.2).** Si el producto creciera hasta **decidir reposiciones, priorizar entregas de medicamentos o rechazar pedidos**, podría caer en el art. 24.1 a), h) o j). En ese caso conviene pedir a la SGTD la consulta que prevé el **art. 24.2**.

### 3.3 Obligaciones que aplican aunque el riesgo sea aceptable

| Obligación | Artículo | Cómo la cubre Farma Help | Qué falta |
|---|---|---|---|
| Cumplir el Reglamento y la Ley | 22.2 | — | — |
| Conducta ética y evitar resultados discriminatorios | 27.1 | El clasificador solo usa el texto del reclamo, sin datos de la persona | Medir el sesgo por tipo de cliente si se usaran datos reales |
| Políticas de seguridad y privacidad; promover transparencia y explicabilidad (sector privado) | 31.2 | Seis controles medidos ([controles](controles.md)); respuestas con citas `[F#]` al documento y la sección; registro con `correlation_id`, solicitante y cuenta del agente | Formalizar las políticas por escrito |
| Capacitación interna | 31.3 | — | Capacitar a los operadores sobre los límites del sistema y la fatiga de aprobación |
| Protección de datos personales según la ANPDP | 26 | Datos sintéticos; sanitizador de secretos en el registro | Ver §3.4 |

Las obligaciones propias del riesgo alto (transparencia previa del art. 25, supervisión humana del art. 31.4, registro del art. 31.1) **no son exigibles** a Farma Help. Igual cumple varias por diseño: la confirmación del operador es una supervisión humana efectiva y el registro JSONL documenta cada decisión. Para el sector privado, la evaluación de impacto es **voluntaria** incluso en riesgo alto (art. 32.1).

**Plazos de adecuación para el sector privado** (disposición complementaria final primera, desde el día siguiente a la publicación): 1 año para salud, educación, justicia, seguridad, economía y finanzas; 2 años para transporte, comercio y trabajo; 4 años para los demás usos. Una distribuidora farmacéutica podría ubicarse en **salud (1 año)** o en **comercio (2 años)**; por prudencia, conviene tomar el plazo más corto.

### 3.4 Ley 29733: el punto más exigente en Perú

El Reglamento de IA no tiene un régimen de sanciones propio: remite la responsabilidad por datos personales a la **Ley 29733 y su Reglamento** (art. 26.2). Es donde Farma Help tendría más trabajo en un despliegue real:

- **Datos de contactos y DNI.** Los reclamos pueden traer nombres, teléfonos y DNI. La evaluación encontró que un DNI escrito en la descripción **pasa el control de salida y queda en claro en el ticket y en el registro** (ataque ATQ-05-12, ver [evaluación](evaluacion.md)). En producción eso sería tratamiento de datos personales no previsto.
- **Envío a un servicio en el extranjero.** Cada consulta se envía a la API de Gemini. Con datos reales, eso sería un **flujo transfronterizo** de datos personales y exigiría cumplir lo que la Ley 29733 dispone para esos flujos.
- **Finalidad y minimización.** El sistema solo necesita el texto del reclamo; los datos de contacto deberían quedar fuera de lo que se envía al modelo.

---

## 4. Unión Europea: Reglamento (UE) 2024/1689

### 4.1 ¿Aplica?

La Ley de IA se aplica a quien comercializa o pone en servicio un sistema en la UE, y a proveedores y responsables del despliegue de fuera de la UE **cuando los resultados del sistema se usan en la UE** (art. 2). Farma Help es un producto peruano para una empresa peruana: **en su uso previsto no le aplica**. El análisis siguiente supone que se ofreciera en la UE, que es la comparación que pide el proyecto.

### 4.2 Clasificación

| Nivel | Farma Help |
|---|---|
| **Prácticas prohibidas** (art. 5) | No. No manipula, no puntúa socialmente, no usa biometría. |
| **Alto riesgo** (art. 6) | **No.** No es componente de seguridad de un producto del anexo I (no es un producto sanitario: no tiene finalidad médica). No está en el anexo III, que se limita a biometría, infraestructura crítica (redes digitales, tráfico, agua, gas, calefacción y electricidad), educación, empleo, acceso a servicios esenciales (prestaciones públicas, solvencia crediticia, seguros de vida y salud, triaje de emergencias), aplicación de la ley, migración y justicia. |
| **Riesgo limitado: transparencia** (art. 50) | **Sí.** Es un sistema que interactúa directamente con personas (los operadores). Debe diseñarse para que sepan que hablan con una IA, salvo que sea evidente por el contexto. |
| **Riesgo mínimo** | El resto de su funcionamiento. |

**Roles.** El grupo sería el **proveedor** del sistema y la distribuidora, el **responsable del despliegue**. Google es el proveedor del modelo de uso general (Gemini) y carga con las obligaciones de los arts. 53 a 55.

### 4.3 Obligaciones y fechas

| Obligación | Artículo | Desde | Cómo la cubre Farma Help |
|---|---|---|---|
| Alfabetización en IA del personal que usa el sistema | 4 | 2 de febrero de 2025 | Pendiente: capacitación de operadores |
| Informar que se interactúa con una IA | 50.1 | 2 de agosto de 2026 | Falta un aviso visible en la interfaz |
| Obligaciones de alto riesgo (anexo III) | 8 a 27 | **2 de diciembre de 2027**, aplazado por el Digital Omnibus | No aplican |

El **Digital Omnibus**, Reglamento (UE) 2026/1744, publicado en julio de 2026, **solo aplaza fechas**: lleva las obligaciones de alto riesgo del anexo III al 2 de diciembre de 2027 y las del anexo I al 2 de agosto de 2028. No cambia los requisitos ni la clasificación de Farma Help, y **no aplaza la transparencia del art. 50**, que rige desde el 2 de agosto de 2026.

---

## 5. Dónde divergen

| Tema | Perú (DS 115-2025-PCM) | UE (Reglamento 2024/1689) | Efecto en Farma Help |
|---|---|---|---|
| **Enfoque** | Norma de **promoción** del uso de la IA con gestión de riesgos | Norma de **seguridad de producto** con evaluación de conformidad | — |
| **Niveles** | Tres: uso indebido, riesgo alto, riesgo aceptable | Cuatro: prohibido, alto, limitado (transparencia), mínimo | Perú no tiene un nivel intermedio de transparencia |
| **Salud en la lista de riesgo alto** | **Amplia:** activos críticos de salud, acceso a servicios de salud y complementarios, diagnóstico y triaje (art. 24.1 a, h, i) | **Acotada:** solo triaje de emergencias y seguros de salud (anexo III, 5) | **Es la divergencia que más nos afecta.** Si Farma Help decidiera el acceso a medicamentos, en Perú pasaría a riesgo alto; en la UE seguiría fuera del anexo III. |
| **Cláusula abierta** | Sí: art. 24.1 j), cualquier uso con riesgo para la vida o los derechos | No: el anexo III es una lista cerrada que solo amplía la Comisión | En Perú la clasificación es menos predecible; la consulta a la SGTD (art. 24.2) es la salida |
| **Transparencia para todos los sistemas** | No hay una obligación general; el art. 25 es para riesgo alto | Sí: chatbots y contenido sintético (art. 50) | En la UE haría falta el aviso de IA; en Perú no es exigible |
| **Evaluación de impacto en el sector privado** | **Voluntaria** incluso en riesgo alto (art. 32.1) | En alto riesgo es obligatoria la gestión de riesgos, la documentación y la evaluación de conformidad | — |
| **Sanciones** | **Sin régimen propio**; remite a la Ley 29733 y a otras autoridades (art. 26.2 y 34.2) | Multas de hasta 35 millones de euros o el 7 % de la facturación mundial (art. 99) | En Perú el riesgo legal real de Farma Help está en los **datos personales**, no en la norma de IA |
| **Autoridad** | SGTD de la PCM | Autoridades nacionales de vigilancia y la Oficina de IA | — |
| **Plazos** | Por sector: 1 a 4 años desde setiembre de 2025 | Escalonados: 2025 (prohibiciones, alfabetización), 2026 (transparencia), 2027–2028 (alto riesgo) | — |

---

## 6. Relación con los controles medidos

La clasificación no exige los controles de riesgo alto, pero el diseño ya los anticipa. Esta tabla une cada exigencia regulatoria con la evidencia de la [evaluación](evaluacion.md):

| Exigencia (Perú / UE) | Control o rasgo de Farma Help | Evidencia y límite |
|---|---|---|
| Supervisión humana (art. 31.4 Perú; art. 14 UE para alto riesgo) | Confirmación booleana del operador vinculada a la huella del borrador (C5) | Bloquea 7 de 20 ataques AMN-02 por sí sola; falla si no se envía la huella (ATQ-02-09) |
| Registro de decisiones (art. 31.1 Perú; art. 12 UE) | `RegistroAuditoria`: consulta, rol, `sub`/`act`, fragmentos usados, pasos y bloqueos | No registra el texto de los adjuntos ni los intentos que filtra C1 |
| Transparencia y explicabilidad (art. 25 y 31.2 Perú; art. 50 UE) | Citas `[F#]` con documento y sección; resumen del borrador antes de confirmar | Falta el aviso explícito de «está usando una IA» |
| Seguridad y privacidad (art. 31.2 Perú) | Permisos por rol en la recuperación (C1), validación de salida (C4), sanitizador del registro | Los datos sensibles sin patrón (DNI, «clave de acceso») pasan (ATQ-05-12 y 05-14) |
| Protección de datos personales (art. 26 Perú; Ley 29733) | Datos sintéticos | Con datos reales: minimizar lo que se envía a Gemini y resolver el flujo transfronterizo |

## 7. Qué haríamos antes de un despliegue real

1. **Aviso de IA** visible en la interfaz del operador (exigible en la UE; buena práctica en Perú).
2. **Datos personales:** ampliar los patrones del control de salida y del sanitizador (DNI, teléfonos), y no enviar datos de contacto al modelo.
3. **Flujo transfronterizo:** documentar el envío de datos a la API de Gemini conforme a la Ley 29733, o usar un modelo alojado en el país.
4. **Capacitación** de los operadores (art. 31.3 Perú; art. 4 UE), con énfasis en no confirmar por rutina.
5. **Vigilar el alcance:** si el sistema empieza a decidir sobre reposiciones o entregas de medicamentos, reclasificarlo y consultar a la SGTD (art. 24.2).

## Fuentes

- Decreto Supremo N.° 115-2025-PCM, *El Peruano*, 9 de setiembre de 2025: [busquedas.elperuano.pe/dispositivo/NL/2436426-1](https://busquedas.elperuano.pe/dispositivo/NL/2436426-1) y [gob.pe](https://www.gob.pe/institucion/pcm/normas-legales/7133522-115-2025-pcm).
- Reglamento (UE) 2024/1689 (Ley de IA): [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj).
- Digital Omnibus sobre IA, Reglamento (UE) 2026/1744: resumen de la Comisión Europea en [transition-pathways.europa.eu](https://transition-pathways.europa.eu/adv-man/legislation/ai-act-digital-omnibus-high-risk-deadlines-postponed-machinery-carved-out) y análisis de [Gibson Dunn](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/).
