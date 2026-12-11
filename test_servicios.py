# pruebas de importacion (strategy), repositorio (singleton) y reportes (factory, polimorfismo)
import os
import tempfile
import unittest
from datetime import date

from importadores import CAMPOS, ImportadorCSV, ImportadorStrategy, ImportadorTXT
from modelo import ErrorDeNegocio, EstadoAtencion, UsuarioAdministrativo
from reportes import Reporte, ReporteConsolidado, ReporteFactory, ReporteIndividual
from repositorio import RepositorioAtenciones
from sistema import SistemaSeguimiento

EJEMPLO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "ejemplo.csv")
DIC_INICIO, DIC_FIN = date(2026, 12, 1), date(2026, 12, 31)


class BaseServicios(unittest.TestCase):

    def setUp(self):
        # limpio el repositorio porque el singleton conserva los datos entre pruebas
        self.repo = RepositorioAtenciones.obtener_instancia()
        self.repo.reiniciar()
        self.sistema = SistemaSeguimiento(UsuarioAdministrativo("U01", "Admin"))
        self.temporales = []

    def tearDown(self):
        for ruta in self.temporales:
            if os.path.exists(ruta):
                os.remove(ruta)

    def archivo_temporal(self, contenido: str, extension: str):
        f = tempfile.NamedTemporaryFile("w", suffix=extension, delete=False, encoding="utf-8")
        f.write(contenido)
        f.close()
        self.temporales.append(f.name)
        return f.name

    def cargar_ejemplo(self):
        return self.sistema.importar_archivo(EJEMPLO)


class PruebasImportacion(BaseServicios):

    def test_ambos_importadores_cumplen_la_estrategia(self):
        self.assertIsInstance(ImportadorCSV(), ImportadorStrategy)
        self.assertIsInstance(ImportadorTXT(), ImportadorStrategy)
        with self.assertRaises(TypeError):          # la estrategia abstracta no se instancia
            ImportadorStrategy()

    def test_importar_csv_de_ejemplo(self):         # RN14
        res = self.cargar_ejemplo()
        self.assertEqual((res.leidos, res.validos, len(res.observados)), (12, 8, 4))
        self.assertEqual(len(self.repo.listar_atenciones()), 3)

    def test_observados_indican_fila_y_motivo(self):  # RN12, RN13
        observados = {o.fila: o.motivo for o in self.cargar_ejemplo().observados}
        self.assertEqual(sorted(observados), [10, 11, 12, 13])
        self.assertIn("DNI", observados[10])
        self.assertIn("Fecha", observados[11])
        self.assertIn("aprobada", observados[12])
        self.assertIn("duplicada", observados[13])

    def test_importador_txt_con_separador(self):
        fila = "A010|E01|Empresa Demo|T010|11223344|06/12/2026|periodico|EV01|Evaluacion medica|completada"
        ruta = self.archivo_temporal("|".join(CAMPOS) + "\n" + fila + "\n", ".txt")
        res = self.sistema.importar_archivo(ruta)
        self.assertEqual((res.leidos, res.validos), (1, 1))
        self.assertIsNotNone(self.repo.buscar_atencion("A010"))

    def test_formato_no_admitido(self):             # RN09
        with self.assertRaises(ErrorDeNegocio):
            self.sistema.importar_archivo("atenciones.xlsx")

    def test_archivo_inexistente(self):
        with self.assertRaises(ErrorDeNegocio):
            self.sistema.importar_archivo("no_existe.csv")

    def test_columnas_incorrectas(self):
        ruta = self.archivo_temporal("codigo,nombre\nA001,Juan\n", ".csv")
        with self.assertRaises(ErrorDeNegocio):
            self.sistema.importar_archivo(ruta)

    def test_reimportar_no_duplica_ni_borra_motivos(self):  # RN15
        self.cargar_ejemplo()
        self.sistema.registrar_motivo("A001", "EV02", "M01", "Volver con la muestra")
        self.cargar_ejemplo()
        atencion = self.repo.buscar_atencion("A001")
        self.assertEqual(len(atencion.obtener_evaluaciones()), 4)
        self.assertIsNotNone(atencion.buscar_evaluacion("EV02").obtener_registro_vigente())


class PruebasRepositorio(BaseServicios):

    def test_singleton_devuelve_la_misma_instancia(self):
        self.assertIs(RepositorioAtenciones.obtener_instancia(), RepositorioAtenciones.obtener_instancia())
        self.assertIs(self.sistema.repositorio, self.repo)

    def test_filtrar_por_estado(self):
        self.cargar_ejemplo()
        res = self.sistema.filtrar_atenciones(estado=EstadoAtencion.PENDIENTE)
        self.assertEqual([a.obtener_codigo() for a in res], ["A001"])

    def test_filtrar_por_rango_de_fechas(self):
        self.cargar_ejemplo()
        res = self.sistema.filtrar_atenciones(inicio=date(2026, 12, 4), fin=date(2026, 12, 4))
        self.assertEqual([a.obtener_codigo() for a in res], ["A002"])

    def test_fecha_inicial_mayor_que_final(self):   # RN38
        with self.assertRaises(ErrorDeNegocio):
            self.sistema.filtrar_atenciones(inicio=DIC_FIN, fin=DIC_INICIO)

    def test_indicadores_generales(self):           # RN39
        self.cargar_ejemplo()
        ind = self.sistema.calcular_indicadores()
        self.assertEqual(ind["total"], 3)
        self.assertEqual(ind["conteo"], {EstadoAtencion.COMPLETA: 1,
                                         EstadoAtencion.EN_VALIDACION: 1,
                                         EstadoAtencion.PENDIENTE: 1})

    def test_motivo_debe_ser_del_catalogo(self):    # RN27
        self.cargar_ejemplo()
        with self.assertRaises(ErrorDeNegocio):
            self.sistema.registrar_motivo("A001", "EV02", "M99", "Accion")


class PruebasReportes(BaseServicios):

    def setUp(self):
        super().setUp()
        self.cargar_ejemplo()
        self.atencion = self.repo.buscar_atencion("A001")

    def individual(self):
        return self.sistema.generar_reporte("individual", atencion=self.atencion)

    def test_fabrica_crea_reporte_individual(self):
        reporte = self.individual()
        self.assertIsInstance(reporte, ReporteIndividual)
        self.assertIsInstance(reporte, Reporte)

    def test_tipo_de_reporte_no_soportado(self):
        with self.assertRaises(ErrorDeNegocio):
            ReporteFactory().crear_reporte("mensual")

    def test_polimorfismo_generar(self):
        reportes = [self.individual(), self.sistema.reporte_consolidado("E01", DIC_INICIO, DIC_FIN)]
        self.assertIsInstance(reportes[1], ReporteConsolidado)
        for reporte in reportes:                    # misma llamada, distinta clase
            self.assertIn("REPORTE", reporte.generar())

    def test_consolidado_solo_de_la_empresa_y_promedio(self):  # RN33, RN40
        reporte = self.sistema.reporte_consolidado("E01", DIC_INICIO, DIC_FIN)
        texto = reporte.generar()
        self.assertIn("A001", texto)
        self.assertIn("A002", texto)
        self.assertNotIn("A003", texto)
        self.assertEqual(reporte.calcular_avance_promedio(), 75.0)

    def test_pendiente_sin_motivo_se_muestra_sin_clasificar(self):  # RN31
        self.assertIn("Pendiente de clasificacion", self.individual().generar())

    def test_reporte_no_muestra_dni_completo(self):  # RN35, RN36
        texto = self.individual().generar()
        self.assertNotIn("45871236", texto)
        self.assertIn("45****36", texto)

    def test_exportar_pdf(self):                    # RN37
        ruta = os.path.join(tempfile.gettempdir(), "reporte_prueba_A001.pdf")
        self.temporales.append(ruta)
        self.individual().exportar_pdf(ruta)
        with open(ruta, "rb") as f:
            self.assertEqual(f.read(4), b"%PDF")


if __name__ == "__main__":
    unittest.main()
