# tf_fp2

# Sistema de seguimiento de exámenes médicos ocupacionales

Proyecto académico desarrollado para MEDILABORIS S.A.C. — Fundamentos de Programación 2, UPC, Grupo 5 (2026-2).

## Descripción

Aplicación de consola en Python que procesa archivos de atenciones ocupacionales y genera información administrativa sobre el avance de las evaluaciones. Busca facilitar el seguimiento de exámenes pendientes y reducir el trabajo manual de elaboración de reportes. Complementa el sistema clínico existente; no registra diagnósticos ni resultados médicos estructurados.

## Funcionalidades

| Opción | Funcionalidad |
|---|---|
| 1 | Importar y validar archivos CSV o TXT, con detalle de filas observadas |
| 2 | Consultar evaluaciones y avance por código de trabajador |
| 3 | Registrar motivos y acciones requeridas para evaluaciones pendientes |
| 4 | Generar reporte individual y exportarlo opcionalmente a PDF |
| 5 | Generar reporte consolidado por empresa y periodo |
| 6 | Filtrar atenciones por empresa, fechas y estado |
| 7 | Consultar indicadores generales y motivos pendientes |
| 8 | Exportar reporte individual a PDF |
| 0 | Salir |

## Tecnologías y requisitos

- Python 3.9 o superior (requisito inferido de la sintaxis; prueba realizada con Python 3.13.5).
- ReportLab para exportar PDF.
- Biblioteca estándar: `csv`, `os`, `abc`, `dataclasses`, `datetime` y `enum`.
- Git y GitHub para control de versiones.

## Instalación y ejecución

```bash
git clone https://github.com/madmen93/tf_fp2.git
cd tf_fp2
python -m venv .venv
```

Activar el entorno virtual en Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

En Linux o macOS:

```bash
source .venv/bin/activate
```

Instalar la dependencia externa y ejecutar desde la raíz del repositorio:

```bash
python -m pip install reportlab
python main.py
```

La versión revisada no incluye `requirements.txt`. El nombre de usuario solicitado al inicio identifica al operador durante la sesión; no constituye autenticación.

## Estructura del proyecto

```text
tf_fp2/
├── main.py           # Menú y entrada del usuario
├── modelo.py         # Entidades, enumeraciones y reglas de negocio
├── repositorio.py    # Repositorio en memoria
├── importadores.py   # Importación y validación CSV/TXT
├── reportes.py       # Reportes y exportación PDF
├── sistema.py        # Coordinación de casos de uso
├── datos/
│   └── ejemplo.csv   # Archivo de prueba
└── README.md
```
### Patrones de diseño

| Patrón | Implementación |
|---|---|
| Singleton | `RepositorioAtenciones.obtener_instancia()` proporciona un repositorio compartido durante la ejecución. |
| Strategy | `ImportadorCSV` e `ImportadorTXT` implementan `ImportadorStrategy`. |
| Simple Factory | `ReporteFactory.crear_reporte()` selecciona `ReporteIndividual` o `ReporteConsolidado`. En el código se denomina Factory Method, aunque su implementación corresponde a una fábrica simple. |

## Reglas de negocio principales

Los tipos de examen admitidos son `preocupacional`, `periodico` y `retiro`. Las evaluaciones pueden estar `completada`, `pendiente de realizacion` o `pendiente de validacion`.

El estado de una atención se deriva de sus evaluaciones:

- **Completa:** todas las evaluaciones están completadas.
- **Pendiente:** al menos una evaluación está pendiente de realización.
- **En validación:** ninguna está pendiente de realización y al menos una está pendiente de validación.

El avance se calcula como `evaluaciones completadas / evaluaciones registradas × 100`. El promedio de empresa es la media aritmética de los avances de las atenciones seleccionadas.

Se validan campos obligatorios, DNI de ocho dígitos, fechas, tipos, estados y duplicados dentro del archivo. Los motivos se seleccionan de un catálogo; solo las evaluaciones pendientes admiten un motivo vigente. Al completar una evaluación se cierra el motivo vigente.

## Formato de entrada

CSV separado por comas o TXT separado por `|`, codificación UTF-8 (admite BOM). Los encabezados deben conservar los siguientes nombres y orden:

```csv
codigo_atencion,codigo_empresa,razon_social,codigo_trabajador,dni,fecha,tipo_examen,codigo_evaluacion,nombre_evaluacion,estado
A001,E01,Empresa Demo,T001,12345678,03/12/2026,preocupacional,EV01,Evaluacion medica,completada
```

Las fechas utilizan `dd/mm/aaaa`. Los valores de las enumeraciones se escriben sin tildes. Cada fila representa una evaluación de una atención.

## Ejemplo de uso y validación

1. Ejecutar `python main.py` e ingresar un nombre de usuario de prueba.
2. Elegir la opción 1 e ingresar `datos/ejemplo.csv`.
3. Consultar `T001` con la opción 2.
4. Generar el reporte individual de `A001` con la opción 4.
5. Generar el consolidado de `E01` del `01/12/2026` al `31/12/2026` con la opción 5.
6. Exportar el reporte individual de `A001` con la opción 8. El archivo `reporte_A001.pdf` se guarda en el directorio de ejecución.

Resultado comprobado con el archivo de ejemplo:

```text
Registros leidos: 12 | validos: 8 | observados: 4
```

| Atención | Avance | Estado |
|---|---:|---|
| A001 | 50 % | Pendiente |
| A002 | 100 % | Completa |
| A003 | 50 % | En validación |

El consolidado de E01 presenta un avance promedio de 75 %. Los cuatro registros observados corresponden a DNI inválido, fecha inválida, estado no permitido y evaluación duplicada. Se comprobó también la generación de un PDF.

## Pruebas unitarias

El proyecto incluye 36 pruebas con `unittest` (biblioteca estándar):

| Archivo | Qué verifica | Pruebas |
|---|---|---|
| `test_modelo.py` | Avance, estado derivado, DNI oculto, motivos de pendiente (RN06, RN11, RN18, RN21–RN30, RN36) | 15 |
| `test_servicios.py` | Importación CSV/TXT (Strategy), repositorio (Singleton), filtros, indicadores y reportes (Factory, polimorfismo, RN31–RN40) | 21 |

Para ejecutarlas, desde la carpeta del proyecto:

```bash
pip install -r requirements.txt
python -m unittest -v
```

Resultado esperado: `Ran 36 tests ... OK`.

## Privacidad, alcance y limitaciones

- Utilizar únicamente datos ficticios o anonimizados en el repositorio y las demostraciones.
- El DNI se muestra parcialmente oculto; esto no equivale a anonimización completa.
- No ingresar diagnósticos ni información clínica en el campo libre de acciones requeridas.
- Los datos y motivos se almacenan en memoria y se pierden al cerrar la aplicación.
- No existe autenticación real ni integración directa con el sistema clínico.
- La completitud del protocolo médico depende de las evaluaciones presentes en el archivo importado.
- La fecha de actualización se obtiene de la modificación del archivo, no de una marca clínica verificada.

## Mejoras futuras

- Incorporar pruebas unitarias y de integración, y un archivo de dependencias.
- Reforzar la validación de identidades y metadatos entre importaciones.
- Incorporar persistencia, autenticación y control de acceso.
- Mejorar el ajuste de líneas y presentación de los PDF.
- Evaluar la integración autorizada con el sistema clínico y la verificación del protocolo completo.

## Equipo

Grupo 5 — Fundamentos de Programación 2, Universidad Peruana de Ciencias Aplicadas (UPC).

- Massiel Solange Benazar Castañeda
- Mónica Andrea Daza Méndez
- Daiyana Sandi Orihuela Quilla
- Piero Benjamin Porras Miguel
- Leidy Luz Torres Dávila

Docente: Miguel Hilario Ramírez.

## Estado del proyecto

Prototipo académico de seguimiento administrativo. No está destinado a uso clínico en producción sin validaciones, controles de seguridad y autorización institucional adicionales.
