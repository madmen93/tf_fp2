# Modelo del dominio: entidades, enumeraciones y reglas del negocio
from enum import Enum
from datetime import date, datetime


class ErrorDeNegocio(Exception):
    """Se lanza cuando una operación incumple una regla de negocio (RN)."""

#Enumeradores
class TipoExamen(Enum):
    PREOCUPACIONAL = "preocupacional"
    PERIODICO = "periodico"
    RETIRO = "retiro"


class EstadoEvaluacion(Enum):
    COMPLETADA = "completada"
    PENDIENTE_REALIZACION = "pendiente de realizacion"
    PENDIENTE_VALIDACION = "pendiente de validacion"


class EstadoAtencion(Enum):
    COMPLETA = "completa"
    EN_VALIDACION = "en validacion"
    PENDIENTE = "pendiente"

#Clases del Modelo
class Empresa:
    def __init__(self, codigo: str, razon_social: str):
        self.__codigo = codigo
        self.__razon_social = razon_social

    def obtener_codigo(self):
        return self.__codigo

    def obtener_razon_social(self):
        return self.__razon_social


class Trabajador:
    def __init__(self, codigo: str, dni: str):
        self.__codigo = codigo
        self.__dni = dni

    def obtener_codigo(self):
        return self.__codigo

    def obtener_dni_oculto(self):
        if len(self.__dni) < 5:
            return "****"
        return self.__dni[:2] + "*" * (len(self.__dni) - 4) + self.__dni[-2:]


class UsuarioAdministrativo:
    def __init__(self, codigo: str, nombre: str, autorizado: bool = True):
        self.__codigo = codigo
        self.__nombre = nombre
        self.__autorizado = autorizado

    def obtener_codigo(self):
        return self.__codigo

    def obtener_nombre(self):
        return self.__nombre

    def puede_registrar_motivo(self):
        return self.__autorizado


class MotivoPendiente:
    def __init__(self, codigo: str, descripcion: str, activo: bool = True):
        self.__codigo = codigo
        self.__descripcion = descripcion
        self.__activo = activo

    def obtener_codigo(self):
        return self.__codigo

    def obtener_descripcion(self):
        return self.__descripcion

    def esta_activo(self):
        return self.__activo


class RegistroPendiente:
    def __init__(self, motivo: MotivoPendiente, accion_requerida: str,
                 usuario: UsuarioAdministrativo):
        # RN27 / RN28 / RN29: catalogo autorizado y usuario autorizado
        if not motivo.esta_activo():
            raise ErrorDeNegocio("El motivo no pertenece al catalogo autorizado (RN27).")
        if not usuario.puede_registrar_motivo():
            raise ErrorDeNegocio("El usuario no esta autorizado para registrar motivos (RN29).")
        if not accion_requerida.strip():
            raise ErrorDeNegocio("La accion requerida es obligatoria (RN28).")
        self.__motivo = motivo
        self.__accion_requerida = accion_requerida.strip()
        self.__usuario = usuario
        self.__fecha_registro = datetime.now()
        self.__vigente = True

    def obtener_motivo(self):
        return self.__motivo

    def obtener_accion(self):
        return self.__accion_requerida

    def obtener_detalle(self):
        return (f"{self.__motivo.obtener_descripcion()} | Accion: {self.__accion_requerida} | "
                f"Registrado por {self.__usuario.obtener_nombre()} el "
                f"{self.__fecha_registro:%d/%m/%Y %H:%M}")

    def esta_vigente(self):
        return self.__vigente

    def cerrar_registro(self):
        self.__vigente = False


class Evaluacion:
    def __init__(self, codigo: str, nombre: str, estado: EstadoEvaluacion):
        self.__codigo = codigo
        self.__nombre = nombre
        self.__estado = estado
        self.__registros_pendientes: list[RegistroPendiente] = []

    def obtener_codigo(self):
        return self.__codigo

    def obtener_nombre(self):
        return self.__nombre

    def obtener_estado(self):
        return self.__estado

    def obtener_registros(self):
        return list(self.__registros_pendientes)

    def actualizar_estado(self, estado: EstadoEvaluacion):
        self.__estado = estado
        if estado == EstadoEvaluacion.COMPLETADA:      # RN30
            for registro in self.__registros_pendientes:
                if registro.esta_vigente():
                    registro.cerrar_registro()

    def esta_completada(self):
        return self.__estado == EstadoEvaluacion.COMPLETADA

    def esta_pendiente_realizacion(self):
        return self.__estado == EstadoEvaluacion.PENDIENTE_REALIZACION

    def esta_pendiente_validacion(self):
        return self.__estado == EstadoEvaluacion.PENDIENTE_VALIDACION

    def registrar_pendiente(self, registro: RegistroPendiente):
        if self.esta_completada():                      # RN26
            raise ErrorDeNegocio("Solo se registra un motivo en una evaluacion pendiente (RN26).")
        for anterior in self.__registros_pendientes:    # un solo motivo vigente
            if anterior.esta_vigente():
                anterior.cerrar_registro()
        self.__registros_pendientes.append(registro)

    def obtener_registro_vigente(self):
        for registro in self.__registros_pendientes:
            if registro.esta_vigente():
                return registro
        return None


class Atencion:
    def __init__(self, codigo: str, trabajador: Trabajador, empresa: Empresa,
                 fecha: date, tipo_examen: TipoExamen,
                 fecha_actualizacion: datetime = None):
        self.__codigo = codigo
        self.__trabajador = trabajador
        self.__empresa = empresa
        self.__fecha = fecha
        self.__tipo_examen = tipo_examen
        self.__fecha_actualizacion = fecha_actualizacion or datetime.now()
        self.__evaluaciones: list[Evaluacion] = []

    def obtener_codigo(self):
        return self.__codigo

    def obtener_trabajador(self):
        return self.__trabajador

    def obtener_empresa(self):
        return self.__empresa

    def obtener_fecha(self):
        return self.__fecha

    def obtener_tipo_examen(self):
        return self.__tipo_examen

    def obtener_fecha_actualizacion(self):
        return self.__fecha_actualizacion

    def actualizar_fecha(self, fecha: datetime):
        self.__fecha_actualizacion = fecha

    def obtener_evaluaciones(self):
        return list(self.__evaluaciones)

    def agregar_evaluacion(self, evaluacion: Evaluacion):
        if self.buscar_evaluacion(evaluacion.obtener_codigo()):     # RN11
            raise ErrorDeNegocio(f"Evaluacion duplicada: {evaluacion.obtener_codigo()} (RN11).")
        self.__evaluaciones.append(evaluacion)

    def buscar_evaluacion(self, codigo: str):
        for ev in self.__evaluaciones:
            if ev.obtener_codigo() == codigo:
                return ev
        return None

    def obtener_pendientes(self):
        return [ev for ev in self.__evaluaciones if not ev.esta_completada()]

    def contar_completadas(self):
        return sum(1 for ev in self.__evaluaciones if ev.esta_completada())

    def calcular_avance(self):
        """RN25: completadas / programadas * 100."""
        if not self.__evaluaciones:
            raise ErrorDeNegocio("La atencion no tiene evaluaciones programadas (RN06).")
        return round(self.contar_completadas() / len(self.__evaluaciones) * 100, 1)

    def obtener_estado(self):
        """RN21-RN24: el estado se deriva de las evaluaciones."""
        if not self.__evaluaciones:
            raise ErrorDeNegocio("La atencion no tiene evaluaciones programadas (RN06).")
        if all(ev.esta_completada() for ev in self.__evaluaciones):
            return EstadoAtencion.COMPLETA
        if any(ev.esta_pendiente_realizacion() for ev in self.__evaluaciones):
            return EstadoAtencion.PENDIENTE
        return EstadoAtencion.EN_VALIDACION