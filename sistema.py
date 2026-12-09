#Sistema: coordina repositorio, importadores y fabrica de reportes

import os
from datetime import date

from importadores import ImportadorCSV, ImportadorStrategy, ImportadorTXT, Resultado
from modelo import (ErrorDeNegocio, EstadoAtencion, MotivoPendiente, RegistroPendiente,
                    UsuarioAdministrativo)
from reportes import ReporteFactory
from repositorio import RepositorioAtenciones

CATALOGO_MOTIVOS = [
    MotivoPendiente("M01", "Muestra de orina no entregada"),
    MotivoPendiente("M02", "Muestra de heces no entregada"),
    MotivoPendiente("M03", "Condicion que requiere reprogramacion de la prueba"),
    MotivoPendiente("M04", "Retiro anticipado del trabajador"),
    MotivoPendiente("M05", "Pendiente de firma o validacion del profesional"),
]


class SistemaSeguimiento:
    def __init__(self, usuario: UsuarioAdministrativo):
        self.usuario = usuario
        self.repositorio = RepositorioAtenciones.obtener_instancia()
        self.fabrica = ReporteFactory()
        self.catalogo = CATALOGO_MOTIVOS

    def _elegir_importador(self, ruta: str):
        ext = os.path.splitext(ruta)[1].lower()
        if ext == ".csv":
            return ImportadorCSV()
        if ext == ".txt":
            return ImportadorTXT()
        raise ErrorDeNegocio("Formato no admitido: use un archivo .csv o .txt (RN09).")

    def importar_archivo(self, ruta: str):
        return self._elegir_importador(ruta).importar(ruta)

    def consultar_trabajador(self, codigo: str):
        atenciones = self.repositorio.atenciones_de_trabajador(codigo)
        if not atenciones:
            raise ErrorDeNegocio(f"No hay atenciones para el trabajador {codigo}.")
        return atenciones

    def obtener_atencion(self, codigo: str):
        atencion = self.repositorio.buscar_atencion(codigo)
        if atencion is None:
            raise ErrorDeNegocio(f"No existe la atencion {codigo}.")
        return atencion

    def registrar_motivo(self, cod_atencion: str, cod_evaluacion: str,
                         cod_motivo: str, accion: str):
        ev = self.obtener_atencion(cod_atencion).buscar_evaluacion(cod_evaluacion)
        if ev is None:
            raise ErrorDeNegocio(f"No existe la evaluacion {cod_evaluacion}.")
        motivo = next((m for m in self.catalogo if m.obtener_codigo() == cod_motivo), None)
        if motivo is None:
            raise ErrorDeNegocio("Motivo no incluido en el catalogo autorizado (RN27).")
        ev.registrar_pendiente(RegistroPendiente(motivo, accion, self.usuario))

    def generar_reporte(self, tipo: str, **datos):
        return self.fabrica.crear_reporte(tipo, **datos)

    def reporte_consolidado(self, cod_empresa: str, inicio: date, fin: date):
        empresa = self.repositorio.buscar_empresa(cod_empresa)
        if empresa is None:
            raise ErrorDeNegocio(f"No existe la empresa {cod_empresa}.")
        return self.generar_reporte("consolidado", empresa=empresa, fecha_inicio=inicio,
                                    fecha_fin=fin, atenciones=self.repositorio.listar_atenciones())

    def filtrar_atenciones(self, **criterios):
        return self.repositorio.filtrar(**criterios)

    def calcular_indicadores(self):
        atenciones = self.repositorio.listar_atenciones()           # RN39
        total = len(atenciones)
        conteo = {e: 0 for e in EstadoAtencion}
        motivos: dict = {}
        for a in atenciones:
            conteo[a.obtener_estado()] += 1
            for ev in a.obtener_pendientes():
                reg = ev.obtener_registro_vigente()
                clave = reg.obtener_motivo().obtener_descripcion() if reg else "Pendiente de clasificacion"
                motivos[clave] = motivos.get(clave, 0) + 1
        return {"total": total, "conteo": conteo, "motivos": motivos}