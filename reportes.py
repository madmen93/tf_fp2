#Jerarquia de reportes (herencia, polimorfismo, abstraccion) y Factory Method

from abc import ABC, abstractmethod
from datetime import date, datetime

from modelo import Atencion, Empresa, EstadoAtencion, ErrorDeNegocio

SIN_CLASIFICAR = "Pendiente de clasificacion"


def _fmt(f: datetime):
    return f.strftime("%d/%m/%Y %H:%M")


class Reporte(ABC):
    def __init__(self, fecha_actualizacion: datetime):
        self._fecha_generacion = datetime.now()          # RN34
        self._fecha_actualizacion = fecha_actualizacion

    def _pie(self):
        return (f"Datos actualizados al: {_fmt(self._fecha_actualizacion)}\n"
                f"Reporte generado el:  {_fmt(self._fecha_generacion)}\n"
                "Informacion administrativa; no incluye diagnosticos ni resultados medicos.")

    @abstractmethod
    def generar(self):
        """Devuelve el contenido del reporte como texto."""

    def exportar_pdf(self, ruta: str) -> None:
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
        except ImportError as error:
            raise ErrorDeNegocio("Falta la libreria reportlab. Instalela con: pip install reportlab") from error
        pdf = canvas.Canvas(ruta, pagesize=A4)
        ancho, alto = A4
        y = alto - 50
        pdf.setFont("Courier", 9)
        for linea in self.generar().split("\n"):
            if y < 50:
                pdf.showPage()
                pdf.setFont("Courier", 9)
                y = alto - 50
            pdf.drawString(40, y, linea[:100])
            y -= 13
        pdf.save()


class ReporteIndividual(Reporte):
    def __init__(self, atencion: Atencion):
        super().__init__(atencion.obtener_fecha_actualizacion())
        self.__atencion = atencion

    def generar(self) -> str:
        a = self.__atencion
        lineas = ["REPORTE INDIVIDUAL DE SEGUIMIENTO", "=" * 60,
                  f"Empresa:    {a.obtener_empresa().obtener_razon_social()}",
                  f"Trabajador: {a.obtener_trabajador().obtener_codigo()} "
                  f"(DNI {a.obtener_trabajador().obtener_dni_oculto()})",
                  f"Atencion:   {a.obtener_codigo()} - {a.obtener_tipo_examen().value} "
                  f"- {a.obtener_fecha():%d/%m/%Y}", "-" * 60]
        for ev in a.obtener_evaluaciones():
            lineas.append(f"* {ev.obtener_nombre()}: {ev.obtener_estado().value}")
            if not ev.esta_completada():
                reg = ev.obtener_registro_vigente()
                if reg:
                    lineas.append(f"    Motivo: {reg.obtener_motivo().obtener_descripcion()}")
                    lineas.append(f"    Accion requerida: {reg.obtener_accion()}")
                else:
                    lineas.append(f"    Motivo: {SIN_CLASIFICAR}")       # RN31
        lineas += ["-" * 60, f"Avance: {a.calcular_avance()} %",
                   f"Estado general: {a.obtener_estado().value}", "", self._pie()]
        return "\n".join(lineas)


class ReporteConsolidado(Reporte):
    def __init__(self, empresa: Empresa, atenciones: list, fecha_inicio: date, fecha_fin: date):
        if fecha_inicio > fecha_fin:                                      # RN38
            raise ErrorDeNegocio("La fecha inicial debe ser menor o igual a la final (RN38).")
        sel = [a for a in atenciones
               if a.obtener_empresa().obtener_codigo() == empresa.obtener_codigo()
               and fecha_inicio <= a.obtener_fecha() <= fecha_fin]        # RN33
        super().__init__(max((a.obtener_fecha_actualizacion() for a in sel), default=datetime.now()))
        self.__empresa, self.__atenciones = empresa, sel
        self.__inicio, self.__fin = fecha_inicio, fecha_fin

    def calcular_avance_promedio(self) -> float:                          # RN40
        if not self.__atenciones:
            return 0.0
        return round(sum(a.calcular_avance() for a in self.__atenciones) / len(self.__atenciones), 1)

    def generar(self) -> str:
        lineas = ["REPORTE CONSOLIDADO POR EMPRESA", "=" * 60,
                  f"Empresa: {self.__empresa.obtener_razon_social()}",
                  f"Periodo: {self.__inicio:%d/%m/%Y} al {self.__fin:%d/%m/%Y}", "-" * 60]
        totales = {e: 0 for e in EstadoAtencion}
        motivos: dict = {}
        for a in self.__atenciones:
            totales[a.obtener_estado()] += 1
            lineas.append(f"{a.obtener_trabajador().obtener_codigo():<8} "
                          f"{a.obtener_codigo():<8} {a.calcular_avance():>5} %  {a.obtener_estado().value}")
            for ev in a.obtener_pendientes():
                reg = ev.obtener_registro_vigente()
                clave = reg.obtener_motivo().obtener_descripcion() if reg else SIN_CLASIFICAR
                motivos[clave] = motivos.get(clave, 0) + 1
        if not self.__atenciones:
            lineas.append("No hay atenciones para los criterios indicados.")
        lineas += ["-" * 60, f"Atenciones: {len(self.__atenciones)}"]
        lineas += [f"  {e.value}: {n}" for e, n in totales.items()]
        lineas.append(f"Avance promedio de la empresa: {self.calcular_avance_promedio()} %")
        if motivos:
            lineas.append("Evaluaciones pendientes por motivo:")
            lineas += [f"  {m}: {n}" for m, n in motivos.items()]
        lineas += ["", self._pie()]
        return "\n".join(lineas)


class ReporteFactory:
    """Factory Method: el menu pide el reporte por tipo sin conocer la clase concreta."""

    def crear_reporte(self, tipo: str, **datos) -> Reporte:
        if tipo == "individual":
            return ReporteIndividual(datos["atencion"])
        if tipo == "consolidado":
            return ReporteConsolidado(datos["empresa"], datos["atenciones"],
                                      datos["fecha_inicio"], datos["fecha_fin"])
        raise ErrorDeNegocio(f"Tipo de reporte no soportado: {tipo}")