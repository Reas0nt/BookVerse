"""Generate the Avance #4 report (Etapa 3, week 15) as a Word document.

Usage (from the repo root): venv/Scripts/python.exe etapa3/semana15-avance4/generar_informe_semana15.py

The evidence (test counts and results) comes from generar_plan_pruebas.recopilar_evidencia(),
so the numbers are observed at generation time. Screenshots are included when capturas/ exists
(see generar_capturas.py). Style follows etapa3/semana14-avance3/generar_informe_semana14.py.
"""

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

import generar_plan_pruebas as plan

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "Informe_Avance4_Semana15.docx"
CAPTURAS = HERE / "capturas"
MEMBERS = plan.MEMBERS

S1_ENUNCIADO = (
    "En esta semana se debe comenzar con la implementación del prototipo web. Para ello deben desarrollar "
    "la estructura básica del sitio y las funcionalidades principales, en base a los requerimientos "
    "funcionales entregados, específicamente: Crear base de datos y Registro Histórico de Condiciones "
    "Ambientales. Para finalizar deben codificar estos requerimientos, presentándolos a su docente con el "
    "objetivo de recibir retroalimentación y posteriormente cargarlo en su Aula Virtual."
)


def _figura(doc, ruta, leyenda, ancho_cm=14):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(2)
    par.add_run().add_picture(str(ruta), width=Cm(ancho_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(8)
    plan._run(cap, leyenda, italic=True, size=9)


def _cita(doc, texto):
    par = plan._parrafo(doc, after=8)
    par.paragraph_format.left_indent = Cm(1)
    par.paragraph_format.right_indent = Cm(1)
    plan._run(par, texto, italic=True)


def construir(doc, evidencia):
    from docx.enum.text import WD_BREAK

    plan._configurar(doc)
    plan._pie_de_pagina(doc, "BookVerse - Registro Histórico de Condiciones Ambientales - Etapa 3 Avance #4 - Página ")
    fecha = datetime.now().strftime("%d/%m/%Y")
    pytest_ = evidencia["pytest"]
    total_pytest = pytest_["mvp"]["aprobadas"] + pytest_["microcontrolador"]["aprobadas"]
    fallidas = pytest_["mvp"]["fallidas"] + pytest_["microcontrolador"]["fallidas"]
    resumen = evidencia["resumen_auto"]
    pi_ok = sum(1 for c in evidencia["pi"] if c["estado"] == "APROBADA")
    auto_ok = sum(1 for a in evidencia["auto"] if a["estado"] == "APROBADA")

    # ---- Cover
    plan._centrado(doc, "Integración de Competencias 2", 16, bold=True, color=plan.COLOR_TITLE, before=90, after=10)
    plan._centrado(doc, "Etapa 3 - Avance #4 (semana 15)", 14, color=plan.COLOR_TITLE, after=30)
    plan._centrado(doc, "Informe de avance: base de datos y Registro Histórico", 22, bold=True,
                   color=plan.COLOR_HEADER, after=10)
    plan._centrado(doc, "Registro Histórico de Condiciones Ambientales - Proyecto BookVerse", 13, after=60)
    plan._tabla(doc, [3000, 6026], ["Dato", "Detalle"], [
        ["Integrantes", ", ".join(MEMBERS)],
        ["Fecha de elaboración", fecha],
        ["Requerimientos", "Crear base de datos; Registro Histórico de Condiciones Ambientales; RF-13 evaluación y ajuste"],
        ["Entregables", "MVP web (mvp/), script del microcontrolador (microcontrolador/), script de la base de datos, "
                        "plan de pruebas de integración, presentación de la etapa"],
    ])
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ---- 1
    doc.add_heading("1. Introducción y objetivo", level=1)
    plan._parrafo(doc, "Este avance da inicio a la implementación del prototipo web de BookVerse. El enunciado de la "
                       "semana 15 indica lo siguiente:")
    _cita(doc, f"\"{S1_ENUNCIADO}\"")
    plan._parrafo(doc, "El objetivo del avance es construir un MVP que cubra las dos funcionalidades principales "
                       "solicitadas: la base de datos y el Registro Histórico de Condiciones Ambientales. Además, el mismo "
                       "MVP sirve de base para la evaluación práctica de la semana 16, que exige presentar el software "
                       "funcionando y validar cada requerimiento, por lo que se incluye el módulo RF-13 de evaluación y ajuste.")

    # ---- 2
    doc.add_heading("2. Resumen de la solución", level=1)
    plan._tabla(doc, [2600, 6426], ["Componente", "Descripción"], [
        ["Backend", "Flask 3.1.3 con SQLite. Punto de entrada: mvp/app.py, con la fábrica create_app()."],
        ["Base de datos", "Esquema SQLite (mvp/schema.sql) traducido desde el esquema RF-11 en MySQL, y datos de ejemplo (mvp/seed.sql)."],
        ["Página", "Registro histórico (static/index.html) y evaluación RF-13 (static/evaluacion.html), con JavaScript sin frameworks."],
        ["Microcontrolador", "Sketch para ESP32 (microcontrolador/bookverse_esp32/) y simulador en Python de la biblioteca estándar."],
        ["RF-13", "Módulo mvp/rf13.py: pruebas de funcionamiento, resultados, desviaciones, observaciones y ajustes."],
    ])
    doc.add_paragraph()

    # ---- 3
    doc.add_heading("3. Base de datos", level=1)
    plan._parrafo(doc, "El script mvp/schema.sql crea las tablas. Es el equivalente en SQLite del esquema RF-11 "
                       "(etapa3/semana13-avance2/schema_rf11.sql, en MySQL). Las diferencias de traducción son las "
                       "siguientes: los tipos ENUM se reemplazan por restricciones CHECK, y la fecha y hora se guarda como "
                       "texto ISO \"YYYY-MM-DDTHH:MM:SS\", que se ordena correctamente en las comparaciones.")
    plan._tabla(doc, [2100, 6926], ["Tabla", "Propósito"], [
        ["sucursal", "Sucursales (nombre único)."],
        ["sensor", "Sensores por sucursal, con tipo TEMPERATURA, HUMEDAD o CONTEO_PERSONAS y ubicación."],
        ["umbral", "Rango mínimo y máximo por sucursal y tipo de sensor (restricción UNIQUE por sucursal y tipo)."],
        ["lectura", "Valor y fecha y hora por sensor. UNIQUE (sensor_id, fecha_hora): un reintento no duplica la lectura."],
        ["alerta", "Alertas FUERA_DE_RANGO vinculadas a la lectura que las causó (lectura_id obligatorio)."],
        ["error_insercion", "Registro de inserciones rechazadas, sin clave externa a propósito, porque el sensor puede no existir."],
        ["prueba_funcionamiento", "Pruebas de RF-13: código, resultado esperado y obtenido, estado, observación y ajuste."],
    ])
    doc.add_paragraph()
    plan._parrafo(doc, "La base se crea sola en mvp/instance/bookverse_rf.db la primera vez que se ejecuta la aplicación, "
                       "con mvp/seed.sql: dos sucursales (\"Sucursal Centro\" y \"Bodega Central\"), tres sensores por "
                       "sucursal y umbrales de 18-24 °C, 40-60 % y 0-150 personas, los mismos de la webapp RF-12.")

    # ---- 4
    doc.add_heading("4. Registro Histórico de Condiciones Ambientales", level=1)
    doc.add_heading("4.1 Rutas de la API", level=2)
    plan._tabla(doc, [3600, 5426], ["Ruta", "Descripción"], [
        ["GET /api/sucursales", "Lista de sucursales."],
        ["GET /api/sensores?sucursal_id=", "Sensores, opcionalmente filtrados por sucursal."],
        ["POST /api/lecturas", "Registra {sensor_id, valor, fecha_hora}. 201 con fuera_de_rango; 400 si es inválida "
                               "(queda en error_insercion); 409 si está duplicada."],
        ["GET /api/lecturas?sucursal_id=&sensor_id=&tipo=&desde=&hasta=&limite=", "Lecturas, la más reciente primero. "
                               "hasta es excluido; límite por defecto 500."],
        ["GET /api/historico/resumen", "Cantidad, promedio, mínimo, máximo y fuera de rango por tipo."],
        ["GET /api/alertas?sucursal_id=&desde=&hasta=", "Alertas registradas."],
        ["GET /api/errores", "Inserciones fallidas."],
        ["GET /", "Página del registro histórico."],
    ])
    doc.add_paragraph()
    doc.add_heading("4.2 Página", level=2)
    plan._parrafo(doc, "La página (static/index.html, con static/historico.js) tiene cuatro bloques:")
    plan._vinetas(doc, [
        "Filtros de sucursal, tipo de sensor, desde y hasta, con el botón Aplicar.",
        "Resumen por tipo (cantidad, promedio, mínimo, máximo y fuera de rango) y tabla de lecturas.",
        "Alertas FUERA_DE_RANGO del período.",
        "Formulario para registrar una lectura manualmente.",
    ])
    doc.add_heading("4.3 Exportación CSV", level=2)
    plan._parrafo(doc, "El botón \"Exportar CSV\" descarga historico_condiciones.csv con las lecturas que se muestran en la "
                       "tabla, con encabezado y codificación UTF-8 con BOM. La exportación se genera en el navegador, "
                       "por lo que no tiene una ruta propia de la API.")

    # ---- 5
    doc.add_heading("5. Script del microcontrolador y simulador", level=1)
    plan._parrafo(doc, "El sketch bookverse_esp32.ino lee un DHT22 (temperatura y humedad) y un sensor de presencia "
                       "(conteo de personas), y envía cada lectura a POST /api/lecturas cada 60 segundos. Los códigos "
                       "de respuesta se tratan así: 201 se considera guardado, 409 no se reintenta, 400 se descarta y "
                       "los errores de red se reintentan hasta tres veces con espera creciente.")
    plan._nota(doc, "Los identificadores SENSOR_ID_* del sketch (T-CEN-01, H-CEN-01 y P-CEN-01) coinciden con los "
                    "sensores de la Sucursal Centro en seed.sql. Para instalar el dispositivo en otra sucursal se "
                    "cambian por los identificadores correspondientes; un sensor inexistente se rechaza con 400.")
    plan._parrafo(doc, "El simulador (microcontrolador/simulador.py, solo biblioteca estándar) reemplaza al hardware en la "
                       "demostración. Genera valores plausibles, con una probabilidad configurable de anomalías, y los envía "
                       "a la API. Con --ciclos 24 y --seed 7 registra 144 lecturas, una por sensor y ciclo.")

    # ---- 6
    doc.add_heading("6. Módulo RF-13: evaluación y ajuste", level=1)
    plan._parrafo(doc, "El módulo mvp/rf13.py implementa el requerimiento RF-13 del caso: registrar pruebas de "
                       "funcionamiento, sus resultados, desviaciones o errores con observación y los ajustes aplicados. "
                       "Las pruebas AUTO-01 a AUTO-05 recorren el flujo real de la API sobre una base temporal separada, "
                       "de modo que no dejan lecturas sintéticas en la base de la aplicación.")
    plan._tabla(doc, [3800, 5226], ["Ruta", "Descripción"], [
        ["GET /api/pruebas?estado=", "Lista de pruebas, con filtro de estado."],
        ["POST /api/pruebas", "Registra una prueba en estado PENDIENTE."],
        ["PUT /api/pruebas/<id>/resultado", "Registra el resultado. DESVIACION y ERROR exigen observación."],
        ["PUT /api/pruebas/<id>/ajuste", "Registra el ajuste. Solo para DESVIACION o ERROR."],
        ["GET /api/pruebas/resumen", "Totales por estado y pruebas con ajuste."],
        ["POST /api/pruebas/automaticas", "Ejecuta AUTO-01 a AUTO-05 y responde el resumen."],
    ])
    doc.add_paragraph()
    plan._parrafo(doc, "La página de evaluación (static/evaluacion.html) muestra el resumen, el botón de pruebas automáticas, "
                       "la tabla de pruebas y los formularios de resultado y ajuste.")

    # ---- 7
    doc.add_heading("7. Pruebas y evidencia", level=1)
    plan._parrafo(doc, f"Las suites pytest cubren la API, el historial, el módulo RF-13 y el simulador: {total_pytest} "
                       f"pruebas aprobadas y {fallidas} fallidas en la ejecución de este informe "
                       f"(mvp: {pytest_['mvp']['aprobadas']}; microcontrolador: {pytest_['microcontrolador']['aprobadas']}).")
    plan._tabla(doc, [1100, 4200, 2400, 1326], ["Caso", "Descripción", "Resultado esperado", "Estado"],
                [[a["codigo"], a["descripcion"], a["esperado"], a["estado"]] for a in evidencia["auto"]])
    doc.add_paragraph()
    plan._parrafo(doc, f"En las pruebas de integración, {pi_ok} de {len(evidencia['pi'])} casos PI se aprobaron. PI-05 "
                       "(exportación CSV) se verifica manualmente en la demostración. El detalle está en el Plan de Pruebas "
                       "de Integración (Plan_Pruebas_Integracion.docx).")
    plan._parrafo(doc, f"Resumen de RF-13 tras las pruebas automáticas: {resumen['total']} pruebas, {auto_ok} aprobadas "
                       f"de las {len(evidencia['auto'])} automáticas, {resumen['desviaciones']} desviaciones y "
                       f"{resumen['errores']} errores.")
    for nombre, leyenda in (
        ("01_registro_historico.png", "Figura 1. Registro Histórico de Condiciones Ambientales tras la simulación de 24 ciclos."),
        ("02_evaluacion_rf13.png", "Figura 2. Evaluación RF-13 con las pruebas automáticas ejecutadas."),
    ):
        ruta = CAPTURAS / nombre
        if ruta.exists():
            _figura(doc, ruta, leyenda)

    # ---- 8
    doc.add_heading("8. Cumplimiento de los entregables de la semana 16", level=1)
    plan._parrafo(doc, "La pauta de la evaluación práctica pide presentar el software operativo y validar cada "
                       "requerimiento. La tabla relaciona cada entregable con su ubicación en el repositorio.")
    plan._tabla(doc, [3000, 3400, 2626], ["Entregable (pauta)", "Ubicación", "Estado"], [
        ["Prototipo de Software (MVP)", "etapa3/semana15-avance4/mvp/", "Entregado"],
        ["Script de cada uno de los requerimientos", "mvp/app.py (registro histórico y RF-11), mvp/rf13.py (RF-13). "
                                                     "RF-10 y RF-12 se mantienen en sus avances anteriores.", "Parcial"],
        ["Script del microcontrolador", "microcontrolador/bookverse_esp32/bookverse_esp32.ino y simulador.py", "Entregado"],
        ["Script de la base de datos", "mvp/schema.sql y mvp/seed.sql", "Entregado"],
        ["Plan de pruebas de integración", "Plan_Pruebas_Integracion.docx", "Entregado"],
        ["Presentación de PPT del proyecto", "Presentacion_Etapa3_BookVerse.pptx", "Entregado"],
    ])
    doc.add_paragraph()
    plan._tabla(doc, [3000, 6026], ["Criterio de evaluación", "Evidencia"], [
        ["Evalúa complejidad y viabilidad técnica del prototipo web",
         "Arquitectura de tres capas (página, API, SQLite) con un solo servidor Flask; decisiones de traducción del esquema "
         "RF-11 descritas en la sección 3."],
        ["Construye prototipos web de solución tecnológica de mediana complejidad",
         "Página de historial con filtros y exportación, y página RF-13, sobre la misma API."],
        ["Construye pruebas de funcionamiento",
         "Casos PI-01 a PI-06, pruebas AUTO-01 a AUTO-05 registradas en RF-13 y suites pytest."],
    ])

    # ---- 9
    doc.add_heading("9. Conclusión", level=1)
    plan._parrafo(doc, "El avance cumple el enunciado de la semana 15: la base de datos y el Registro Histórico de "
                       "Condiciones Ambientales están implementados y probados, el microcontrolador (con su simulador) "
                       "envía lecturas a la API y el módulo RF-13 registra los resultados de las pruebas. Quedan como "
                       "pendientes la verificación manual de la exportación CSV, la prueba con el hardware ESP32 real y "
                       "la configuración de los identificadores de sensor del sketch.")

    doc.save(OUTPUT)
    return OUTPUT


def main():
    evidencia = plan.recopilar_evidencia()
    salida = construir(Document(), evidencia)
    print(f"[ÉXITO] Archivo '{salida.name}' generado correctamente.")


if __name__ == "__main__":
    main()
