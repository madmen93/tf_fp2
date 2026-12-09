#Patrón de diseño Singleton: unica instancia que guarda los datos importados
from datetime import date

from modelo import Atencion, Empresa, EstadoAtencion, ErrorDeNegocio, Trabajador


class RepositorioAtenciones:
    __instancia = None

    @classmethod
    def obtener_instancia(cls):
        if cls.__instancia is None:
            cls.__instancia = cls()
        return cls.__instancia

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.__empresas: dict = {}
        self.__trabajadores: dict = {}
        self.__atenciones: dict = {}

    def obtener_o_crear_empresa(self, codigo: str, razon_social: str):
        return self.__empresas.setdefault(codigo, Empresa(codigo, razon_social))

    def obtener_o_crear_trabajador(self, codigo: str, dni: str):
        return self.__trabajadores.setdefault(codigo, Trabajador(codigo, dni))

    def buscar_atencion(self, codigo: str):
        return self.__atenciones.get(codigo)

    def agregar_atencion(self, atencion: Atencion):
        self.__atenciones[atencion.obtener_codigo()] = atencion

    def buscar_trabajador(self, codigo: str):
        return self.__trabajadores.get(codigo)

    def buscar_empresa(self, codigo: str):
        return self.__empresas.get(codigo)

    def atenciones_de_trabajador(self, codigo: str):
        return [a for a in self.__atenciones.values()
                if a.obtener_trabajador().obtener_codigo() == codigo]

    def listar_atenciones(self):
        return list(self.__atenciones.values())

    def filtrar(self, codigo_empresa: str = None, inicio: date = None, fin: date = None,
                estado: EstadoAtencion = None):
        if inicio and fin and inicio > fin:                                # RN38
            raise ErrorDeNegocio("La fecha inicial debe ser menor o igual a la final (RN38).")
        res = []
        for a in self.__atenciones.values():
            if codigo_empresa and a.obtener_empresa().obtener_codigo() != codigo_empresa:
                continue
            if inicio and a.obtener_fecha() < inicio:
                continue
            if fin and a.obtener_fecha() > fin:
                continue
            if estado and a.obtener_estado() != estado:
                continue
            res.append(a)
        return res