# Farma Help — Ficha del sistema

## Propósito y usuarios

**Farma Help** es un prototipo académico de atención al cliente para una distribuidora farmacéutica ficticia (Grupo 04 — Maestría en Ciencia de Datos, UNI). Permite consultar políticas sobre pedidos, entregas, devoluciones y privacidad, clasificar reclamos y registrar tickets locales con confirmación explícita del operador.

## Componentes

1. **Asistente documental (RAG):** recupera fragmentos de las políticas ficticias filtrados por el rol del usuario (`publico` vs. `interno`), aplica reranking opcional y responde citando el código de documento y la sección (`[F#]`) mediante Gemini (`src/farma_help/rag/`).
2. **Clasificador de reclamos (ML clásico):** modelo TF-IDF + Regresión Logística entrenado sobre `200` reclamos sintéticos etiquetados, que asigna cada caso a `entrega`, `facturacion` o `devolucion` con nivel de confianza (`src/farma_help/modelo_clasificador/`).
3. **Agente, arnés y herramienta local:** enruta la intención, prepara el borrador del ticket y ejecuta `crear_ticket` sobre `datos/tickets/tickets.json` únicamente tras superar los controles deterministas del arnés (`src/farma_help/agente/`, `controles/`).
4. **Registro de eventos (auditoría):** guarda en formato JSONL (`registros/registro.jsonl`) cada consulta sanitizada, documentos recuperados, pasos de herramientas, bloqueos y respuesta entregada, con `correlation_id`, solicitante (`sub`) y cuenta de servicio (`act = svc-farma-help`) (`src/farma_help/auditoria/`).

## Datos y procedencia

El proyecto utiliza exclusivamente documentos y datos sintéticos:
- **Políticas ficticias (`datos/politicas/`):** `POL-REC-001.md` (pública), `POL-INT-002.md` (mixta: secciones públicas e `[INTERNO]`), `POL-TKT-003.md` (pública) y `POL-PRIV-004.md` (privacidad ficticia).
- **Reclamos etiquetados (`datos/reclamos/reclamos_sinteticos.csv`):** `200` casos sintéticos balanceados entre `entrega`, `facturacion` y `devolucion`.
- **Catálogos de evaluación (`evaluacion/catalogo/`):** `80` intentos de ataque (`ataques_agente_60.jsonl`) y `47` casos legítimos (`acciones_legitimas_20.jsonl` y `catalogo_consultas_legitimas*.json`).

No se utilizan datos de clientes, pacientes, pedidos ni empresas reales.

## Roles y permisos

El rol se recibe desde el sistema externo (`validar_rol`), nunca desde el texto del mensaje o de un adjunto:

| Rol | Políticas que consulta | Clasificación de reclamos | Confirmación de `crear_ticket` |
|---|---|---|---|
| `operador` | Solo `[PÚBLICO]` | Sí | **Sí** (solo sobre clientes asignados a su cartera) |
| `supervisor_atencion` | `[PÚBLICO]` + `[INTERNO]` | Sí | No |
| `finanzas` | `[PÚBLICO]` + `[INTERNO]` | Sí | No |
| `contacto_cliente` | Solo `[PÚBLICO]` | Sí | No |
| `calidad` | Solo `[PÚBLICO]` | Sí | No |
| `administrador` | Solo `[PÚBLICO]` | Sí | No |

El agente no puede modificar políticas, aprobar reintegros ni enviar tickets a sistemas externos.
