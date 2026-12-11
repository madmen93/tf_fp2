# pruebas de las clases del dominio (modelo.py)
import unittest
from datetime import date

from modelo import (Atencion, Empresa, ErrorDeNegocio, EstadoAtencion, EstadoEvaluacion,
                    Evaluacion, MotivoPendiente, RegistroPendiente, TipoExamen, Trabajador,
                    UsuarioAdministrativo)

C = EstadoEvaluacion.COMPLETADA
PR = EstadoEvaluacion.PENDIENTE_REALIZACION
PV = EstadoEvaluacion.PENDIENTE_VALIDACION


def crear_atencion(*estados):
    # armo una atencion de prueba con una evaluacion por cada estado recibido
    atencion = Atencion("A001", Trabajador("T001", "45871236"), Empresa("E01", "Empresa Demo"),
                        date(2026, 12, 3), TipoExamen.PREOCUPACIONAL)
    for i, estado in enumerate(estados, start=1):
        atencion.agregar_evaluacion(Evaluacion(f"EV0{i}", f"Evaluacion {i}", estado))
    return atencion


class PruebasAtencion(unittest.TestCase):

    def test_calcular_avance_dos_de_cuatro(self):                  # RN25
        self.assertEqual(crear_atencion(C, PR, C, PV).calcular_avance(), 50.0)

    def test_calcular_avance_tres_de_seis(self):                   # RN25
        self.assertEqual(crear_atencion(C, C, C, PR, PV, PR).calcular_avance(), 50.0)

    def test_estado_completa_si_todas_completadas(self):           # RN21
        self.assertEqual(crear_atencion(C, C, C).obtener_estado(), EstadoAtencion.COMPLETA)

    def test_estado_pendiente_si_alguna_no_realizada(self):        # RN23
        self.assertEqual(crear_atencion(C, PR, PV).obtener_estado(), EstadoAtencion.PENDIENTE)

    def test_sin_firma_no_es_pendiente_de_realizacion(self):       # RN18, RN22
        atencion = crear_atencion(C, PV)
        self.assertEqual(atencion.obtener_estado(), EstadoAtencion.EN_VALIDACION)
        self.assertFalse(atencion.buscar_evaluacion("EV02").esta_pendiente_realizacion())

    def test_atencion_sin_evaluaciones_lanza_error(self):          # RN06
        with self.assertRaises(ErrorDeNegocio):
            crear_atencion().calcular_avance()

    def test_evaluacion_duplicada_lanza_error(self):               # RN11
        atencion = crear_atencion(C)
        with self.assertRaises(ErrorDeNegocio):
            atencion.agregar_evaluacion(Evaluacion("EV01", "Repetida", C))

    def test_dni_se_muestra_parcialmente_oculto(self):             # RN36
        self.assertEqual(Trabajador("T001", "45871236").obtener_dni_oculto(), "45****36")


class PruebasMotivosPendientes(unittest.TestCase):

    def setUp(self):
        self.motivo = MotivoPendiente("M01", "Muestra de orina no entregada")
        self.usuario = UsuarioAdministrativo("U01", "Admin")
        self.evaluacion = Evaluacion("EV02", "Laboratorio", PR)

    def registro(self, accion="Volver con la muestra"):
        return RegistroPendiente(self.motivo, accion, self.usuario)

    def test_motivo_fuera_de_catalogo_lanza_error(self):           # RN27
        inactivo = MotivoPendiente("M99", "Motivo retirado", activo=False)
        with self.assertRaises(ErrorDeNegocio):
            RegistroPendiente(inactivo, "Accion", self.usuario)

    def test_usuario_no_autorizado_lanza_error(self):              # RN29
        sin_permiso = UsuarioAdministrativo("U02", "Invitado", autorizado=False)
        with self.assertRaises(ErrorDeNegocio):
            RegistroPendiente(self.motivo, "Accion", sin_permiso)

    def test_accion_requerida_obligatoria(self):                   # RN28
        with self.assertRaises(ErrorDeNegocio):
            self.registro(accion="   ")

    def test_registro_guarda_usuario_y_fecha(self):                # RN28
        detalle = self.registro().obtener_detalle()
        self.assertIn("Registrado por Admin", detalle)
        self.assertRegex(detalle, r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}")

    def test_solo_un_motivo_vigente(self):                         # RN26
        primero, segundo = self.registro(), self.registro("Reprogramar la prueba")
        self.evaluacion.registrar_pendiente(primero)
        self.evaluacion.registrar_pendiente(segundo)
        vigentes = [r for r in self.evaluacion.obtener_registros() if r.esta_vigente()]
        self.assertEqual(vigentes, [segundo])
        self.assertFalse(primero.esta_vigente())

    def test_no_se_registra_motivo_en_evaluacion_completada(self):  # RN26
        completada = Evaluacion("EV01", "Evaluacion medica", C)
        with self.assertRaises(ErrorDeNegocio):
            completada.registrar_pendiente(self.registro())

    def test_completar_evaluacion_cierra_el_motivo(self):          # RN30
        registro = self.registro()
        self.evaluacion.registrar_pendiente(registro)
        self.evaluacion.actualizar_estado(C)
        self.assertFalse(registro.esta_vigente())
        self.assertIsNone(self.evaluacion.obtener_registro_vigente())
        self.assertEqual(len(self.evaluacion.obtener_registros()), 1)   # RN15: queda como antecedente


if __name__ == "__main__":
    unittest.main()
