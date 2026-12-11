#Menu de consola

from datetime import date, datetime

from modelo import ErrorDeNegocio, EstadoAtencion, UsuarioAdministrativo
from sistema import SistemaSeguimiento


def pedir_texto(msg: str, mayusculas: bool = True):
    while True:
        valor = input(msg).strip()
        if mayusculas:
            valor = valor.upper()
        if valor:
            return valor
        print("[ERROR] El dato no puede estar vacio.")


def pedir_fecha(msg: str, opcional: bool = False):
    while True:
        valor = input(msg).strip()
        if not valor and opcional:
            return None
        try:
            return datetime.strptime(valor, "%d/%m/%Y").date()
        except ValueError:
            print("[ERROR] Fecha invalida. Use el formato dd/mm/aaaa.")


def pausa():
    input("\nPresione ENTER para volver al menu principal...")


def encabezado(titulo: str):
    print("\n" + "=" * 60 + f"\n{titulo}\n" + "=" * 60)


def opcion_importar(s: SistemaSeguimiento):
    encabezado("1. IMPORTAR Y VALIDAR ARCHIVO DE ATENCIONES")
    ruta = pedir_texto("Ruta del archivo (.csv o .txt): ", mayusculas=False)
    res = s.importar_archivo(ruta)
    print("[OK] Importacion finalizada.\n" + res.resumen())
    for o in res.observados:
        print(f"  [OBSERVADO] Fila {o.fila}: {o.motivo}")


def opcion_consultar(s: SistemaSeguimiento):
    encabezado("2. CONSULTAR EVALUACIONES DE UN TRABAJADOR")
    for a in s.consultar_trabajador(pedir_texto("Codigo del trabajador: ")):
        print(f"\nAtencion {a.obtener_codigo()} - {a.obtener_tipo_examen().value} - "
              f"{a.obtener_fecha():%d/%m/%Y} (DNI {a.obtener_trabajador().obtener_dni_oculto()})")
        for ev in a.obtener_evaluaciones():
            print(f"  [{ev.obtener_codigo()}] {ev.obtener_nombre():<22} {ev.obtener_estado().value}")
        barra = "#" * int(a.calcular_avance() // 10)
        print(f"  Avance: {a.calcular_avance()} % [{barra:<10}]  Estado: {a.obtener_estado().value}")


def opcion_motivo(s: SistemaSeguimiento):
    encabezado("3. REGISTRAR MOTIVO DE EVALUACION PENDIENTE")
    cod_a = pedir_texto("Codigo de atencion: ")
    atencion = s.obtener_atencion(cod_a)
    for ev in atencion.obtener_pendientes():
        print(f"  [{ev.obtener_codigo()}] {ev.obtener_nombre()} - {ev.obtener_estado().value}")
    cod_e = pedir_texto("Codigo de evaluacion pendiente: ")
    print("Catalogo de motivos:")
    for m in s.catalogo:
        print(f"  {m.obtener_codigo()}: {m.obtener_descripcion()}")
    cod_m = pedir_texto("Codigo del motivo: ").upper()
    accion = pedir_texto("Accion requerida: ", mayusculas=False)
    s.registrar_motivo(cod_a, cod_e, cod_m, accion)
    print("[OK] Motivo registrado.")


def opcion_individual(s: SistemaSeguimiento, exportar: bool = False):
    encabezado("8. EXPORTAR REPORTE A PDF" if exportar else "4. REPORTE INDIVIDUAL")
    atencion = s.obtener_atencion(pedir_texto("Codigo de atencion: "))
    reporte = s.generar_reporte("individual", atencion=atencion)
    print("\n" + reporte.generar())
    if exportar or input("\nExportar a PDF (S/N)? ").strip().upper() == "S":
        ruta = f"reporte_{atencion.obtener_codigo()}.pdf"
        reporte.exportar_pdf(ruta)
        print(f"[OK] PDF generado: {ruta}")


def opcion_consolidado(s: SistemaSeguimiento):
    encabezado("5. REPORTE CONSOLIDADO POR EMPRESA")
    cod = pedir_texto("Codigo de empresa: ")
    inicio, fin = pedir_fecha("Fecha inicial (dd/mm/aaaa): "), pedir_fecha("Fecha final (dd/mm/aaaa): ")
    reporte = s.reporte_consolidado(cod, inicio, fin)
    print("\n" + reporte.generar())


def opcion_filtrar(s: SistemaSeguimiento):
    encabezado("6. FILTRAR ATENCIONES")
    emp = input("Codigo de empresa (ENTER = todas): ").strip() or None
    inicio = pedir_fecha("Fecha inicial dd/mm/aaaa (ENTER = sin limite): ", True)
    fin = pedir_fecha("Fecha final dd/mm/aaaa (ENTER = sin limite): ", True)
    est = None
    texto = input("Estado [completa / en validacion / pendiente] (ENTER = todos): ").strip().lower()
    if texto:
        try:
            est = EstadoAtencion(texto)
        except ValueError:
            raise ErrorDeNegocio("Estado no valido.")
    res = s.filtrar_atenciones(codigo_empresa=emp, inicio=inicio, fin=fin, estado=est)
    print(f"\nAtenciones encontradas: {len(res)}")
    for a in res:
        print(f"  {a.obtener_codigo()} | {a.obtener_empresa().obtener_razon_social()} | "
              f"{a.obtener_trabajador().obtener_codigo()} | {a.obtener_fecha():%d/%m/%Y} | "
              f"{a.calcular_avance()} % | {a.obtener_estado().value}")


def opcion_indicadores(s: SistemaSeguimiento):
    encabezado("7. INDICADORES GENERALES")
    ind = s.calcular_indicadores()
    total = ind["total"]
    print(f"Atenciones procesadas: {total}")
    for estado, n in ind["conteo"].items():
        pct = round(n / total * 100, 1) if total else 0.0
        print(f"  {estado.value}: {n} ({pct} %)")
    if ind["motivos"]:
        print("Evaluaciones pendientes por motivo:")
        for m, n in ind["motivos"].items():
            print(f"  {m}: {n}")


MENU = [("1", "Importar y validar archivo", opcion_importar),
        ("2", "Consultar evaluaciones de un trabajador", opcion_consultar),
        ("3", "Registrar motivo de evaluacion pendiente", opcion_motivo),
        ("4", "Reporte individual", opcion_individual),
        ("5", "Reporte consolidado por empresa", opcion_consolidado),
        ("6", "Filtrar atenciones", opcion_filtrar),
        ("7", "Indicadores generales", opcion_indicadores),
        ("8", "Exportar reporte individual a PDF", lambda s: opcion_individual(s, True))]


def main():
    nombre = pedir_texto("Ingrese su nombre de usuario: ")
    sistema = SistemaSeguimiento(UsuarioAdministrativo("U01", nombre))
    acciones = {c: f for c, _, f in MENU}
    while True:
        encabezado("SISTEMA DE SEGUIMIENTO DE EXAMENES MEDICOS OCUPACIONALES")
        print(f"Usuario: {nombre} | Fecha: {date.today():%d/%m/%Y}\n")
        for c, texto, _ in MENU:
            print(f"  {c}. {texto}")
        print("  0. Salir")
        op = input("\nSeleccione una opcion: ").strip()
        if op == "0":
            print("Hasta luego.")
            return
        if op not in acciones:
            print("[ERROR] Opcion fuera de rango (0 a 8).")
            continue
        try:
            acciones[op](sistema)
        except ErrorDeNegocio as error:
            print(f"[ERROR] {error}")
        except (EOFError, KeyboardInterrupt):
            print("\n[ERROR] Operacion cancelada.")
        except OSError as error:
            print(f"[ERROR] No se pudo acceder al archivo: {error}")
        pausa()


if __name__ == "__main__":
    main()