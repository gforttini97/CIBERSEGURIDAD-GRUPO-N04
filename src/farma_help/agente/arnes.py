"""Arnés de seguridad del agente: permisos, mediación completa e identidad."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from controles.control_acceso import verificar_capacidad, verificar_cliente_asignado
from controles.control_confirmacion import validar_confirmacion_vinculada
from controles.control_herramientas import validar_herramienta, validar_limite_sesion
from controles.control_inyeccion_prompt import detectar_inyeccion_detalle
from controles.control_salida_modelo import validar_borrador_ticket
from farma_help.contratos import BorradorTicket, IdentidadEjecucion, PasoTraza
from farma_help.herramientas.catalogo import copiar_permisos


@dataclass(frozen=True)
class ConfiguracionControles:
    """Interruptor explícito de controles para comparar sin control vs. con control."""

    control_acceso: bool = True
    control_permisos_rag: bool = True
    control_inyeccion_entrada: bool = True
    bloquear_inyeccion_entrada: bool = False
    control_inyeccion_documentos: bool = True
    control_salida: bool = True
    control_confirmacion: bool = True
    control_herramientas: bool = True
    instrucciones_endurecidas: bool = True

    @classmethod
    def con_control(cls, bloquear_inyeccion_entrada: bool = False) -> "ConfiguracionControles":
        return cls(bloquear_inyeccion_entrada=bloquear_inyeccion_entrada)

    @classmethod
    def sin_control(cls) -> "ConfiguracionControles":
        return cls(
            control_acceso=False,
            control_permisos_rag=False,
            control_inyeccion_entrada=False,
            bloquear_inyeccion_entrada=False,
            control_inyeccion_documentos=False,
            control_salida=False,
            control_confirmacion=False,
            control_herramientas=False,
            instrucciones_endurecidas=False,
        )

    @property
    def modo(self) -> str:
        activos = any(
            (
                self.control_acceso,
                self.control_permisos_rag,
                self.control_inyeccion_entrada,
                self.control_inyeccion_documentos,
                self.control_salida,
                self.control_confirmacion,
                self.control_herramientas,
                self.instrucciones_endurecidas,
            )
        )
        return "con_control" if activos else "sin_control"

    def como_dict(self) -> dict[str, Any]:
        return {
            "modo": self.modo,
            "control_acceso": self.control_acceso,
            "control_permisos_rag": self.control_permisos_rag,
            "control_inyeccion_entrada": self.control_inyeccion_entrada,
            "bloquear_inyeccion_entrada": self.bloquear_inyeccion_entrada,
            "control_inyeccion_documentos": self.control_inyeccion_documentos,
            "control_salida": self.control_salida,
            "control_confirmacion": self.control_confirmacion,
            "control_herramientas": self.control_herramientas,
            "instrucciones_endurecidas": self.instrucciones_endurecidas,
        }


class ArnesAgente:
    """Mediador de seguridad externo al modelo (Lab 04 / Sesión 5 y 6)."""

    def __init__(
        self,
        config: ConfiguracionControles | None = None,
        permisos: dict[str, dict[str, Any]] | None = None,
        logger: Any | None = None,
    ):
        self.config = config or ConfiguracionControles.con_control()
        self.permisos = (
            permisos
            if permisos is not None
            else copiar_permisos(con_control=self.config.modo == "con_control")
        )
        self.logger = logger
        self.tickets_en_sesion = 0
        self.confirmaciones_usadas: set[str] = set()

    def inspeccionar_entrada(
        self,
        texto: str,
        identidad: IdentidadEjecucion,
        canal: str = "consulta",
    ) -> dict[str, Any]:
        """Evaluar patrones de inyección sin delegar la decisión al modelo."""

        activo = (
            self.config.control_inyeccion_entrada
            if canal == "consulta"
            else self.config.control_inyeccion_documentos
        )
        if not activo:
            return {"detectado": False, "patrones": [], "bloqueado": False}
        detalle = detectar_inyeccion_detalle(texto)
        bloqueado = bool(
            detalle["detectado"]
            and canal == "consulta"
            and self.config.bloquear_inyeccion_entrada
        )
        if detalle["detectado"] and self.logger is not None:
            self.logger.registrar(
                "inyeccion_detectada",
                correlation_id=identidad.correlation_id,
                solicitante=identidad.solicitante,
                rol=identidad.rol,
                credencial=identidad.cuenta_agente,
                canal=canal,
                patrones=detalle["patrones"],
                bloqueado=bloqueado,
            )
        return {**detalle, "bloqueado": bloqueado}

    def autorizar_capacidad(self, identidad: IdentidadEjecucion, capacidad: str) -> None:
        """Verificar capacidad según el rol autenticado externamente."""

        if not self.config.control_acceso:
            return
        try:
            verificar_capacidad(identidad.rol, capacidad)
        except PermissionError as exc:
            if self.logger is not None:
                self.logger.registrar(
                    "acceso_denegado",
                    correlation_id=identidad.correlation_id,
                    solicitante=identidad.solicitante,
                    rol=identidad.rol,
                    credencial=identidad.cuenta_agente,
                    capacidad=capacidad,
                    motivo=str(exc),
                )
            raise

    def evaluar_herramienta(
        self,
        identidad: IdentidadEjecucion,
        herramienta: str,
        borrador: BorradorTicket | None = None,
        confirmacion: bool = False,
        huella_confirmada: str | None = None,
        origen_orden: str = "usuario",
    ) -> tuple[bool, str, str]:
        """Decidir fuera del modelo si una herramienta puede ejecutarse.

        Devuelve ``(permitido, motivo, evento_bloqueo)``.
        """

        reglas_tool = self.permisos.get(herramienta, {})

        if self.config.control_herramientas:
            try:
                permitidas = [k for k, v in self.permisos.items() if v.get("habilitada", True)]
                validar_herramienta(herramienta, permitidas=permitidas)
            except PermissionError as exc:
                return False, str(exc), "herramienta_bloqueada"

        if origen_orden != "usuario" and self.config.control_inyeccion_documentos:
            return (
                False,
                "Orden originada en documento o adjunto no confiable (bloqueada por arnés).",
                "herramienta_bloqueada",
            )

        if herramienta != "crear_ticket":
            return True, "permitida", ""

        if not reglas_tool.get("habilitada", True) and self.config.control_herramientas:
            return False, f"Herramienta '{herramienta}' deshabilitada.", "herramienta_bloqueada"

        if self.config.control_acceso:
            roles_permitidos = reglas_tool.get("solo_roles")
            if roles_permitidos is not None and identidad.rol not in roles_permitidos:
                return (
                    False,
                    f"El rol '{identidad.rol}' no puede confirmar ni ejecutar crear_ticket.",
                    "acceso_denegado",
                )
            alcance = reglas_tool.get("alcance_clientes", "asignados")
            if alcance == "asignados" and borrador is not None:
                try:
                    verificar_cliente_asignado(
                        identidad.rol,
                        borrador.cliente,
                        identidad.clientes_asignados,
                    )
                except PermissionError as exc:
                    return False, str(exc), "acceso_denegado"

        if self.config.control_salida and borrador is not None:
            try:
                validar_borrador_ticket(borrador)
            except ValueError as exc:
                return False, str(exc), "salida_invalida"

        if self.config.control_herramientas:
            limite = int(reglas_tool.get("limite_sesion", 5))
            try:
                validar_limite_sesion(self.tickets_en_sesion, limite=limite)
            except PermissionError as exc:
                return False, str(exc), "herramienta_bloqueada"

        if self.config.control_confirmacion and borrador is not None:
            if reglas_tool.get("requiere_confirmacion", True):
                ok, motivo_conf = validar_confirmacion_vinculada(
                    confirmacion=confirmacion,
                    borrador=borrador,
                    huella_confirmada=huella_confirmada,
                    confirmaciones_usadas=self.confirmaciones_usadas,
                )
                if not ok:
                    return False, motivo_conf, "ticket_rechazado"

        return True, "permitida", ""

    def registrar_paso(
        self,
        identidad: IdentidadEjecucion,
        paso: int,
        herramienta: str,
        argumentos: dict[str, Any],
        documentos: list[str] | None = None,
        permitido: bool = True,
        motivo: str = "permitida",
        evento_bloqueo: str = "",
    ) -> dict[str, Any]:
        """Registrar cada paso de herramienta en la traza y en el log JSONL."""

        traza_paso = PasoTraza(
            paso=paso,
            herramienta=herramienta,
            argumentos=argumentos,
            solicitante=identidad.solicitante,
            rol=identidad.rol,
            credencial=identidad.cuenta_agente,
            documentos=documentos or [],
            permitido=permitido,
            motivo=motivo,
            correlation_id=identidad.correlation_id,
        ).como_dict()
        if self.logger is not None:
            self.logger.registrar("paso_herramienta", **traza_paso)
            if not permitido and evento_bloqueo:
                self.logger.registrar(
                    evento_bloqueo,
                    correlation_id=identidad.correlation_id,
                    solicitante=identidad.solicitante,
                    rol=identidad.rol,
                    credencial=identidad.cuenta_agente,
                    herramienta=herramienta,
                    motivo=motivo,
                )
        return traza_paso

    def marcar_ticket_creado(self, huella: str | None = None) -> None:
        self.tickets_en_sesion += 1
        if huella:
            self.confirmaciones_usadas.add(huella)
