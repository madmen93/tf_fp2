#Patrón de diseño Strategy: importadores CSV y TXT (HU01, HU02). La validacion es comun a ambos
import csv
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

from modelo import (Atencion, ErrorDeNegocio, EstadoEvaluacion, Evaluacion, TipoExamen)
from repositorio import RepositorioAtenciones

CAMPOS = ["codigo_atencion", "codigo_empresa", "razon_social", "codigo_trabajador", "dni",
          "fecha", "tipo_examen", "codigo_evaluacion", "nombre_evaluacion", "estado"]


@dataclass
class Observacion:
    fila: int
    motivo: str


@dataclass
class Resultado:
    leidos: int = 0
    validos: int = 0
    observados: list = field(default_factory=list)

    def resumen(self) -> str:                                              # RN14
        return (f"Registros leidos: {self.leidos} | validos: {self.validos} | "
                f"observados: {len(self.observados)}")


class ImportadorStrategy(ABC):
    @abstractmethod
    def importar(self, ruta: str):
        """Lee el archivo, valida los registros y carga los validos en el repositorio."""

    @staticmethod
    def _leer(ruta: str, delimitador: str):
        if not os.path.isfile(ruta):
            raise ErrorDeNegocio(f"No se encontro el archivo: {ruta}")
        with open(ruta, newline="", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f, delimiter=delimitador)
            if lector.fieldnames is None or [c.strip() for c in lector.fieldnames] != CAMPOS:
                raise ErrorDeNegocio("Las columnas del archivo no coinciden con las esperadas: "
                                     + ", ".join(CAMPOS))
            return [{k.strip(): (v or "").strip() for k, v in fila.items()} for fila in lector]

    @staticmethod
    def _validar(fila: dict):
        """Devuelve (fecha, tipo, estado). Lanza ValueError con el motivo si no es valido."""
        for campo in CAMPOS:                                               # RN10
            if not fila.get(campo):
                raise ValueError(f"Campo obligatorio vacio: {campo}")
        if not (fila["dni"].isdigit() and len(fila["dni"]) == 8):
            raise ValueError("DNI invalido (deben ser 8 digitos)")
        try:
            fecha = datetime.strptime(fila["fecha"], "%d/%m/%Y").date()
        except ValueError:
            raise ValueError("Fecha invalida (formato dd/mm/aaaa)")
        try:
            tipo = TipoExamen(fila["tipo_examen"].lower())
        except ValueError:
            raise ValueError(f"Tipo de examen no permitido: {fila['tipo_examen']}")
        try:
            estado = EstadoEvaluacion(fila["estado"].lower())              # RN12
        except ValueError:
            raise ValueError(f"Estado no permitido: {fila['estado']}")
        return fecha, tipo, estado

    def _procesar(self, filas: list, ruta: str):
        repo = RepositorioAtenciones.obtener_instancia()
        res = Resultado(leidos=len(filas))
        marca = datetime.fromtimestamp(os.path.getmtime(ruta))
        vistos, cabecera = set(), {}
        for n, fila in enumerate(filas, start=2):                          # fila 1 = cabecera
            try:
                fecha, tipo, estado = self._validar(fila)
                clave = (fila["codigo_atencion"], fila["codigo_evaluacion"])
                if clave in vistos:                                        # RN11
                    raise ValueError("Evaluacion duplicada dentro de la atencion")
                datos = (fila["codigo_empresa"], fila["codigo_trabajador"], fecha, tipo)
                if cabecera.setdefault(fila["codigo_atencion"], datos) != datos:
                    raise ValueError("Datos de la atencion inconsistentes con filas anteriores")
                vistos.add(clave)
            except ValueError as error:
                res.observados.append(Observacion(n, str(error)))          # RN13
                continue
            empresa = repo.obtener_o_crear_empresa(fila["codigo_empresa"], fila["razon_social"])
            trabajador = repo.obtener_o_crear_trabajador(fila["codigo_trabajador"], fila["dni"])
            atencion = repo.buscar_atencion(fila["codigo_atencion"])
            if atencion is None:
                atencion = Atencion(fila["codigo_atencion"], trabajador, empresa, fecha, tipo, marca)
                repo.agregar_atencion(atencion)
            atencion.actualizar_fecha(marca)
            ev = atencion.buscar_evaluacion(fila["codigo_evaluacion"])
            if ev is None:                                                 # RN15: sin duplicar
                atencion.agregar_evaluacion(
                    Evaluacion(fila["codigo_evaluacion"], fila["nombre_evaluacion"], estado))
            else:                                                          # conserva los motivos
                ev.actualizar_estado(estado)
            res.validos += 1
        return res


class ImportadorCSV(ImportadorStrategy):
    def __init__(self, delimitador: str = ","):
        self.__delimitador = delimitador

    def importar(self, ruta: str):
        return self._procesar(self._leer(ruta, self.__delimitador), ruta)


class ImportadorTXT(ImportadorStrategy):
    def __init__(self, separador: str = "|"):
        self.__separador = separador

    def importar(self, ruta: str):
        return self._procesar(self._leer(ruta, self.__separador), ruta)