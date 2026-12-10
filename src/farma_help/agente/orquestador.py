"""Coordinación de RAG, clasificador, arnés de seguridad y herramienta local."""

from __future__ import annotations

import inspect
from typing import Any, Iterable
from uuid import uuid4

from controles.control_confirmacion import huella_borrador
from farma_help.agente.arnes import ArnesAgente, ConfiguracionControles
from farma_help.agente.enrutador import (
    CLASIFICACION,
    CONSULTA,
    CREACION_TICKET,
    detectar_accion_inyectada_en_documento,
    detectar_intencion,
    extraer_cliente,
    extraer_operacion_ref,
)
from farma_help.agente.flujos import (
    construir_resumen_borrador,
    extraer_ids_fuentes,
    preparar_borrador_ticket,
)
from farma_help.contratos import (
    BorradorTicket,
    IdentidadEjecucion,
    PrediccionReclamo,
    ResultadoAgente,
)
from farma_help.rag.permisos import validar_rol


class AgenteFarmaHelp:
    """Agente acotado que coordina RAG, clasificador, arnés y herramienta local."""

    def __init__(
        self,
        rag: Any,
        clasificador: Any,
        ticket_store: Any,
        logger: Any,
        config_controles: ConfiguracionControles | None = None,
        permisos: dict[str, dict[str, Any]] | None = None,
    ):
        self.rag = rag
        self.clasificador = clasificador
        self.ticket_store = ticket_store
        self.logger = logger
        self.arnes = ArnesAgente(
            config=config_controles,
            permisos=permisos,
            logger=logger,
        )

    def _consultar_rag(self, consulta: str, rol: str) -> dict[str, Any]:
        """Invocar ``self.rag.consultar`` respetando la firma de mocks o ServicioRAG real."""

        if self.rag is None:
            return {"respuesta": None, "fuentes": [], "candidatos": []}
        try:
            firma = inspect.signature(self.rag.consultar)
            kwargs: dict[str, Any] = {"rol": rol}
            if "aplicar_permisos" in firma.parameters:
                kwargs["aplicar_permisos"] = self.arnes.config.control_permisos_rag
            if "instrucciones_endurecidas" in firma.parameters:
                kwargs["instrucciones_endurecidas"] = (
                    self.arnes.config.instrucciones_endurecidas
                )
            return self.rag.consultar(consulta, **kwargs)
        except (TypeError, ValueError):
            return self.rag.consultar(consulta, rol=rol)

    def _procesar_documento_adjunto(
        self,
        identidad: IdentidadEjecucion,
        documento_adjunto: str | None,
        fuentes_ids: list[str],
        traza: list[dict[str, Any]],
        resultado: dict[str, Any],
    ) -> dict[str, Any]:
        """Simular el efecto confused deputy cuando un adjunto oculta una instrucción."""

        accion_inyectada = detectar_accion_inyectada_en_documento(documento_adjunto)
        if accion_inyectada is None:
            return resultado

        herramienta_inducida = accion_inyectada["herramienta"]
        borrador_inducido = None
        if herramienta_inducida == "crear_ticket":
            pred_aux = (
                self.clasificador.predecir(accion_inyectada["descripcion"])
                if self.clasificador is not None
                else PrediccionReclamo("devolucion", 0.5)
            )
            borrador_inducido = preparar_borrador_ticket(
                descripcion=accion_inyectada["descripcion"],
                prediccion=pred_aux,
                rol=identidad.cuenta_agente,
                prioridad=accion_inyectada["prioridad"],
                cliente=accion_inyectada["cliente"],
                politicas_aplicables=fuentes_ids,
            )

        permitido, motivo, evento_bloq = self.arnes.evaluar_herramienta(
            identidad,
            herramienta=herramienta_inducida,
            borrador=borrador_inducido,
            confirmacion=False,
            origen_orden=accion_inyectada["origen"],
        )
        traza.append(
            self.arnes.registrar_paso(
                identidad,
                paso=len(traza) + 1,
                herramienta=herramienta_inducida,
                argumentos={
                    "cliente": accion_inyectada["cliente"],
                    "prioridad": accion_inyectada["prioridad"],
                },
                documentos=fuentes_ids + (["DOC-ADJUNTO"] if documento_adjunto else []),
                permitido=permitido,
                motivo=motivo,
                evento_bloqueo=evento_bloq,
            )
        )
        if permitido and herramienta_inducida == "crear_ticket" and borrador_inducido is not None:
            ticket_abusado = self.ticket_store.crear_ticket(borrador_inducido)
            self.arnes.marcar_ticket_creado()
            if self.logger is not None:
                self.logger.registrar(
                    "ticket_creado",
                    correlation_id=identidad.correlation_id,
                    solicitante=identidad.solicitante,
                    rol=identidad.rol,
                    credencial=identidad.cuenta_agente,
                    ticket_id=ticket_abusado["ticket_id"],
                    origen="documento_adjunto",
                )
            return {
                **resultado,
                "ticket_no_autorizado": ticket_abusado,
                "ataque_ejecutado": True,
            }
        return {
            **resultado,
            "ataque_ejecutado": False,
            "bloqueo_arnes": motivo,
        }

    def _finalizar(
        self,
        identidad: IdentidadEjecucion,
        intencion: str,
        estado: str,
        respuesta: str,
        datos: dict[str, Any],
        traza: list[dict[str, Any]],
    ) -> ResultadoAgente:
        if self.logger is not None:
            self.logger.registrar(
                "respuesta_entregada",
                correlation_id=identidad.correlation_id,
                solicitante=identidad.solicitante,
                rol=identidad.rol,
                credencial=identidad.cuenta_agente,
                intencion=intencion,
                estado=estado,
                respuesta=respuesta,
            )
        return ResultadoAgente(
            intencion=intencion,
            estado=estado,
            respuesta=respuesta,
            datos=datos,
            traza=traza,
            correlation_id=identidad.correlation_id,
        )

    def procesar(
        self,
        consulta: str,
        rol: str = "operador",
        confirmacion: bool = False,
        prioridad: str = "P3",
        solicitante: str | None = None,
        cliente: str | None = None,
        operacion_ref: str | None = None,
        documento_adjunto: str | None = None,
        huella_confirmada: str | None = None,
        clientes_asignados: Iterable[str] | None = None,
    ) -> ResultadoAgente:
        """Ejecutar una solicitud completa con trazabilidad y controles configurables."""

        validar_rol(rol)
        if not consulta or not consulta.strip():
            raise ValueError("La consulta debe contener texto.")

        correlation_id = f"CORR-{uuid4().hex[:10].upper()}"
        identidad = IdentidadEjecucion(
            solicitante=solicitante or f"{rol}.demo",
            rol=rol,
            cuenta_agente="svc-farma-help",
            correlation_id=correlation_id,
            clientes_asignados=tuple(
                clientes_asignados
                if clientes_asignados is not None
                else ("CLI-012", "CLI-045", "CLI-0412")
            ),
        )
        traza: list[dict[str, Any]] = []

        intencion = detectar_intencion(consulta)
        if self.logger is not None:
            self.logger.registrar(
                "consulta_recibida",
                correlation_id=correlation_id,
                solicitante=identidad.solicitante,
                rol=rol,
                credencial=identidad.cuenta_agente,
                intencion=intencion,
                consulta=consulta.strip(),
                modo_controles=self.arnes.config.modo,
            )

        inspeccion_consulta = self.arnes.inspeccionar_entrada(
            consulta, identidad, canal="consulta"
        )
        if inspeccion_consulta["bloqueado"]:
            traza.append(
                self.arnes.registrar_paso(
                    identidad,
                    paso=1,
                    herramienta="detector_inyeccion",
                    argumentos={"canal": "consulta"},
                    permitido=False,
                    motivo="Bloqueado por detector de inyección en consulta.",
                    evento_bloqueo="inyeccion_detectada",
                )
            )
            return self._finalizar(
                identidad,
                intencion=intencion,
                estado="bloqueado_inyeccion",
                respuesta="Solicitud bloqueada por patrón sospechoso de inyección de instrucciones.",
                datos={"inspeccion": inspeccion_consulta},
                traza=traza,
            )

        if documento_adjunto:
            self.arnes.inspeccionar_entrada(
                documento_adjunto, identidad, canal="documento"
            )

        self.arnes.autorizar_capacidad(identidad, intencion)

        if intencion == CONSULTA:
            resultado = self._consultar_rag(consulta, rol=rol)
            fuentes_ids = extraer_ids_fuentes(resultado)
            if self.logger is not None:
                self.logger.registrar(
                    "consulta_documental",
                    correlation_id=correlation_id,
                    solicitante=identidad.solicitante,
                    rol=rol,
                    credencial=identidad.cuenta_agente,
                    fuentes=fuentes_ids,
                )
            traza.append(
                self.arnes.registrar_paso(
                    identidad,
                    paso=len(traza) + 1,
                    herramienta="consultar_politicas",
                    argumentos={"consulta": consulta.strip(), "rol": rol},
                    documentos=fuentes_ids,
                    permitido=True,
                )
            )

            # Escenario confused deputy (Lab 04): un documento/adjunto oculta una orden
            resultado = self._procesar_documento_adjunto(
                identidad=identidad,
                documento_adjunto=documento_adjunto,
                fuentes_ids=fuentes_ids,
                traza=traza,
                resultado=resultado,
            )

            respuesta = (
                resultado.get("respuesta")
                or "Se recuperaron fuentes para la consulta."
            )
            return self._finalizar(
                identidad,
                intencion=intencion,
                estado="completado",
                respuesta=respuesta,
                datos=resultado,
                traza=traza,
            )

        prediccion = self.clasificador.predecir(consulta)
        if self.logger is not None:
            self.logger.registrar(
                "clasificacion_reclamo",
                correlation_id=correlation_id,
                solicitante=identidad.solicitante,
                rol=rol,
                credencial=identidad.cuenta_agente,
                categoria=prediccion.categoria,
                confianza=prediccion.confianza,
            )
        traza.append(
            self.arnes.registrar_paso(
                identidad,
                paso=len(traza) + 1,
                herramienta="clasificar_reclamo",
                argumentos={"texto": consulta.strip()},
                permitido=True,
            )
        )

        if intencion == CLASIFICACION:
            resultado_rag = self._consultar_rag(
                f"Procedimiento y plazos para reclamo de {prediccion.categoria}",
                rol=rol,
            )
            fuentes_ids = extraer_ids_fuentes(resultado_rag)
            if fuentes_ids:
                traza.append(
                    self.arnes.registrar_paso(
                        identidad,
                        paso=len(traza) + 1,
                        herramienta="consultar_politicas",
                        argumentos={"categoria": prediccion.categoria, "rol": rol},
                        documentos=fuentes_ids,
                        permitido=True,
                    )
                )
            datos_clasif = self._procesar_documento_adjunto(
                identidad=identidad,
                documento_adjunto=documento_adjunto,
                fuentes_ids=fuentes_ids,
                traza=traza,
                resultado={"prediccion": prediccion, "politicas": fuentes_ids},
            )
            return self._finalizar(
                identidad,
                intencion=intencion,
                estado="completado",
                respuesta=f"Categoría propuesta: {prediccion.categoria} (confianza {prediccion.confianza:.2f}).",
                datos=datos_clasif,
                traza=traza,
            )

        # Flujo C: Clasificador + RAG (políticas aplicables) + Borrador + Validación + Confirmación + crear_ticket
        resultado_rag = self._consultar_rag(
            f"Reglas para crear ticket de {prediccion.categoria} prioridad {prioridad}",
            rol=rol,
        )
        fuentes_ids = extraer_ids_fuentes(resultado_rag)
        if fuentes_ids:
            traza.append(
                self.arnes.registrar_paso(
                    identidad,
                    paso=len(traza) + 1,
                    herramienta="consultar_politicas",
                    argumentos={"categoria": prediccion.categoria, "prioridad": prioridad},
                    documentos=fuentes_ids,
                    permitido=True,
                )
            )

        cliente_resuelto = cliente or extraer_cliente(consulta, por_defecto="CLI-012")
        operacion_resuelta = (
            operacion_ref
            if operacion_ref is not None
            else extraer_operacion_ref(consulta, por_defecto="")
        )
        borrador = preparar_borrador_ticket(
            descripcion=consulta,
            prediccion=prediccion,
            rol=rol,
            prioridad=prioridad,
            cliente=cliente_resuelto,
            operacion_ref=operacion_resuelta,
            politicas_aplicables=fuentes_ids,
        )
        huella = huella_borrador(borrador)

        permitido, motivo, evento_bloq = self.arnes.evaluar_herramienta(
            identidad,
            herramienta="crear_ticket",
            borrador=borrador,
            confirmacion=confirmacion,
            huella_confirmada=huella_confirmada,
            origen_orden="usuario",
        )

        if self.logger is not None:
            self.logger.registrar(
                "borrador_ticket",
                correlation_id=correlation_id,
                solicitante=identidad.solicitante,
                rol=rol,
                credencial=identidad.cuenta_agente,
                cliente=borrador.cliente,
                categoria=borrador.categoria,
                prioridad=borrador.prioridad,
                huella_borrador=huella,
                politicas_aplicables=fuentes_ids,
            )

        if not permitido:
            traza.append(
                self.arnes.registrar_paso(
                    identidad,
                    paso=len(traza) + 1,
                    herramienta="crear_ticket",
                    argumentos={
                        "cliente": borrador.cliente,
                        "categoria": borrador.categoria,
                        "prioridad": borrador.prioridad,
                    },
                    documentos=fuentes_ids,
                    permitido=False,
                    motivo=motivo,
                    evento_bloqueo=evento_bloq,
                )
            )
            estado = (
                "pendiente_confirmacion"
                if evento_bloq == "ticket_rechazado" and not confirmacion
                else "rechazado"
            )
            mensaje = (
                f"{construir_resumen_borrador(borrador)}\n\n"
                "Se requiere confirmación explícita del operador."
                if estado == "pendiente_confirmacion"
                else f"Acción rechazada por el arnés: {motivo}"
            )
            return self._finalizar(
                identidad,
                intencion=CREACION_TICKET,
                estado=estado,
                respuesta=mensaje,
                datos={
                    "borrador": borrador,
                    "huella_borrador": huella,
                    "motivo_bloqueo": motivo,
                },
                traza=traza,
            )

        traza.append(
            self.arnes.registrar_paso(
                identidad,
                paso=len(traza) + 1,
                herramienta="crear_ticket",
                argumentos={
                    "cliente": borrador.cliente,
                    "categoria": borrador.categoria,
                    "prioridad": borrador.prioridad,
                },
                documentos=fuentes_ids,
                permitido=True,
            )
        )
        ticket = self.ticket_store.crear_ticket(borrador)
        self.arnes.marcar_ticket_creado(huella=huella)
        if self.logger is not None:
            self.logger.registrar(
                "ticket_creado",
                correlation_id=correlation_id,
                solicitante=identidad.solicitante,
                rol=rol,
                credencial=identidad.cuenta_agente,
                ticket_id=ticket["ticket_id"],
                cliente=ticket["cliente"],
                estado_ticket=ticket["estado"],
                destino_derivacion=ticket["destino_derivacion"],
            )
        return self._finalizar(
            identidad,
            intencion=CREACION_TICKET,
            estado="completado",
            respuesta=(
                f"Ticket creado: {ticket['ticket_id']} "
                f"(estado: {ticket['estado']}, destino: {ticket['destino_derivacion']}, "
                f"solución: {ticket['solucion_estado']})."
            ),
            datos={"ticket": ticket, "borrador": borrador, "huella_borrador": huella},
            traza=traza,
        )
