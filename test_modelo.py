"""Pruebas unitarias del modelo (Atencion, Evaluacion, RegistroPendiente) - TF FP2, Grupo 5
Responsable: Massiel Benazar (QA)

Ejecución (desde la carpeta del proyecto):
    python -m unittest -v test_modelo   (o todas: python -m unittest -v)

Cada prueba indica entre paréntesis la regla de negocio (RN) o la historia de usuario (HU)
que verifica. Solo se usa la biblioteca estándar (unittest).
"""
import unittest
from datetime import date, datetime

from modelo import (Atencion, Empresa, ErrorDeNegocio, EstadoAtencion, EstadoEvaluacion,
                    Evaluacion, MotivoPendiente, RegistroPendiente, TipoExamen, Trabajador,
                    UsuarioAdministrativo)

C = EstadoEvaluacion.COMPLETADA
PR = EstadoEvaluacion.PENDIENTE_REALIZACION
PV = EstadoEvaluacion.PENDIENTE_VALIDACION


def crear_atencion(*estados, codigo="A100", empresa=None, fecha=date(2026, 12, 3)):
    """Crea una atención con una evaluación por cada estado indicado."""
    empresa = empresa or Empresa("E01", "Constructora Andina SAC")
    atencion = Atencion(codigo, Trabajador("T100", "45871236"), empresa, fecha,
                        TipoExamen.PREOCUPACIONAL, datetime(2026, 12, 3, 9, 0))
    for i, estado in enumerate(estados, start=1):
        atencion.agregar_evaluacion(Evaluacion(f"EV{i:02d}", f"Evaluacion {i}", estado))
    return atencion


USUARIO = UsuarioAdministrativo("U01", "Tester")
MOTIVO = MotivoPendiente("M01", "Muestra de orina no entregada")


# =============================================================================
# 1. MODELO: avance, estado derivado y reglas de las evaluaciones
# =============================================================================
class PruebasAtencion(unittest.TestCase):

    def test_calcular_avance_dos_de_cuatro(self):                       # RN25, HU08
        atencion = crear_atencion(C, PR, C, PV)
        self.assertEqual(atencion.calcular_avance(), 50.0)

    def test_calcular_avance_tres_de_seis(self):                        # RN25, HU08
        atencion = crear_atencion(C, C, C, PR, PR, PV)
        self.assertEqual(atencion.calcular_avance(), 50.0)

    def test_estado_completa_si_todas_completadas(self):                # RN21
        self.assertEqual(crear_atencion(C, C, C).obtener_estado(), EstadoAtencion.COMPLETA)

    def test_estado_pendiente_si_alguna_no_realizada(self):             # RN23, RN24
        self.assertEqual(crear_atencion(C, PV, PR).obtener_estado(), EstadoAtencion.PENDIENTE)

    def test_sin_firma_no_es_pendiente_de_realizacion(self):            # RN18, RN22
        atencion = crear_atencion(C, PV)
        self.assertEqual(atencion.obtener_estado(), EstadoAtencion.EN_VALIDACION)

    def test_atencion_sin_evaluaciones_lanza_error(self):               # RN06
        atencion = crear_atencion()
        with self.assertRaises(ErrorDeNegocio):
            atencion.calcular_avance()

    def test_evaluacion_duplicada_lanza_error(self):                    # RN11
        atencion = crear_atencion(C)
        with self.assertRaises(ErrorDeNegocio):
            atencion.agregar_evaluacion(Evaluacion("EV01", "Repetida", C))

    def test_dni_se_muestra_parcialmente_oculto(self):                  # RN36
        self.assertEqual(Trabajador("T1", "45871236").obtener_dni_oculto(), "45****36")


class PruebasMotivosPendientes(unittest.TestCase):

    def test_no_se_registra_motivo_en_evaluacion_completada(self):      # RN26
        ev = Evaluacion("EV01", "Laboratorio", C)
        with self.assertRaises(ErrorDeNegocio):
            ev.registrar_pendiente(RegistroPendiente(MOTIVO, "Entregar muestra", USUARIO))

    def test_solo_un_motivo_vigente(self):                              # RN26
        ev = Evaluacion("EV01", "Laboratorio", PR)
        ev.registrar_pendiente(RegistroPendiente(MOTIVO, "Entregar muestra", USUARIO))
        ev.registrar_pendiente(RegistroPendiente(MOTIVO, "Volver el lunes", USUARIO))
        vigentes = [r for r in ev.obtener_registros() if r.esta_vigente()]
        self.assertEqual(len(vigentes), 1)
        self.assertEqual(ev.obtener_registro_vigente().obtener_accion(), "Volver el lunes")

    def test_completar_evaluacion_cierra_el_motivo(self):               # RN30, RN15
        ev = Evaluacion("EV01", "Laboratorio", PR)
        ev.registrar_pendiente(RegistroPendiente(MOTIVO, "Entregar muestra", USUARIO))
        ev.actualizar_estado(C)
        self.assertIsNone(ev.obtener_registro_vigente())
        self.assertEqual(len(ev.obtener_registros()), 1)      # se conserva como antecedente

    def test_motivo_fuera_de_catalogo_lanza_error(self):                # RN27
        inactivo = MotivoPendiente("M99", "No autorizado", activo=False)
        with self.assertRaises(ErrorDeNegocio):
            RegistroPendiente(inactivo, "Accion", USUARIO)

    def test_usuario_no_autorizado_lanza_error(self):                   # RN29
        sin_permiso = UsuarioAdministrativo("U02", "Invitado", autorizado=False)
        with self.assertRaises(ErrorDeNegocio):
            RegistroPendiente(MOTIVO, "Accion", sin_permiso)

    def test_accion_requerida_obligatoria(self):                        # RN28
        with self.assertRaises(ErrorDeNegocio):
            RegistroPendiente(MOTIVO, "   ", USUARIO)

    def test_registro_guarda_usuario_y_fecha(self):                     # RN28
        detalle = RegistroPendiente(MOTIVO, "Entregar muestra", USUARIO).obtener_detalle()
        self.assertIn("Tester", detalle)
        self.assertIn(f"{datetime.now():%d/%m/%Y}", detalle)


if __name__ == "__main__":
    unittest.main(verbosity=2)
