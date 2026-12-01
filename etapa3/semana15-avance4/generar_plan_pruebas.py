"""Generate the integration test plan (Etapa 3, Avance #4, week 15) as a Word document.

Usage (from the repo root): venv/Scripts/python.exe etapa3/semana15-avance4/generar_plan_pruebas.py

The plan is not typed by hand: recopilar_evidencia() runs the integration cases PI-01..PI-06
and the automatic checks AUTO-01..05 against a temporary database outside the repository, and
runs the pytest suites of mvp/ and microcontrolador/. The observed results are written into the
document. generar_informe_semana15.py and generar_presentacion_etapa3.py reuse this function.
"""

import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MVP = HERE / "mvp"
MICRO = HERE / "microcontrolador"
OUTPUT = HERE / "Plan_Pruebas_Integracion.docx"
SEED_FILE = MVP / "seed.sql"

sys.path.insert(0, str(MVP))
from app import create_app  # noqa: E402  (MVP module, path added above)
from db import connect  # noqa: E402
from rf13 import PRUEBAS_AUTOMATICAS  # noqa: E402

FONT = "Calibri"
MEMBERS = ["Bastián Andrade", "María Ojeda", "Maicol Ulloa"]
COLOR_TITLE = "2C3E50"
COLOR_HEADER = "34495E"
COLOR_ZEBRA = "ECF0F1"
COLOR_BORDER = "BDC3C7"
COLOR_CODE = "F2F4F4"
COLOR_NOTE = "FCF3CF"

PASOS_PI = {
    "PI-01": "1. Enviar POST /api/lecturas con sensor T-CEN-01, valor 22.5 y fecha_hora 2026-12-01T09:00:00.",
    "PI-02": "1. Usar el id devuelto en PI-01. 2. Consultar la tabla lectura de la base de datos.",
    "PI-03": "1. Enviar POST /api/lecturas con sensor T-CEN-01, valor 30 (fuera de 18-24 °C) y fecha_hora 2026-12-01T09:05:00. 2. Consultar la tabla alerta por lectura_id.",
    "PI-04": "1. Enviar POST /api/lecturas de H-CEN-01 (valor 50) a las 09:00. 2. Consultar GET /api/lecturas?sucursal_id=1&tipo=TEMPERATURA&desde=2026-12-01T09:00:00&hasta=2026-12-01T09:05:00.",
    "PI-05": "1. Abrir /static/index.html. 2. Aplicar filtros. 3. Pulsar \"Exportar CSV\" y abrir el archivo descargado.",
    "PI-06": "1. Contar las filas de GET /api/errores. 2. Enviar POST /api/lecturas con valor \"abc\". 3. Contar de nuevo.",
}
ESTADO_MANUAL = "PENDIENTE (manual)"


# ---------- Evidence: real runs ----------

def _seed_pi_cases():
    """PI-01..06 exactly as seeded in seed.sql (codigo, descripcion, resultado esperado)."""
    texto = SEED_FILE.read_text(encoding="utf-8")
    patron = re.compile(r"\('(PI-\d{2})', '([^']*)', '([^']*)', 'PENDIENTE'")
    return [(codigo, descripcion, esperado) for codigo, descripcion, esperado in patron.findall(texto)]


def _consulta(db_path, sql, params=()):
    conn = connect(db_path)
    try:
        return [tuple(fila) for fila in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def _lectura(sensor_id, valor, fecha_hora):
    return {"sensor_id": sensor_id, "valor": valor, "fecha_hora": fecha_hora}


def _ejecutar_pi(client, db_path):
    """Runs PI-01..PI-06 through the API and the database. Returns {codigo: (ok, obtenido)}."""
    resultados = {}

    r1 = client.post("/api/lecturas", json=_lectura("T-CEN-01", 22.5, "2026-12-01T09:00:00"))
    id1 = r1.get_json().get("id")
    resultados["PI-01"] = (r1.status_code == 201 and isinstance(id1, int),
                           f"HTTP {r1.status_code}, id={id1}")

    fila = _consulta(db_path, "SELECT sensor_id, valor, fecha_hora FROM lectura WHERE id = ?", (id1,))
    resultados["PI-02"] = (fila == [("T-CEN-01", 22.5, "2026-12-01T09:00:00")],
                           f"Filas en lectura: {fila}")

    r3 = client.post("/api/lecturas", json=_lectura("T-CEN-01", 30, "2026-12-01T09:05:00"))
    id3 = r3.get_json().get("id")
    alertas = _consulta(db_path, "SELECT tipo, lectura_id FROM alerta WHERE lectura_id = ?", (id3,))
    resultados["PI-03"] = (
        r3.status_code == 201 and r3.get_json().get("fuera_de_rango") is True
        and alertas == [("FUERA_DE_RANGO", id3)],
        f"HTTP {r3.status_code}, alertas={alertas}",
    )

    client.post("/api/lecturas", json=_lectura("H-CEN-01", 50, "2026-12-01T09:00:00"))
    r4 = client.get("/api/lecturas?sucursal_id=1&tipo=TEMPERATURA"
                    "&desde=2026-12-01T09:00:00&hasta=2026-12-01T09:05:00")
    pares = [(f["sensor_id"], f["fecha_hora"]) for f in r4.get_json()]
    resultados["PI-04"] = (
        r4.status_code == 200 and pares == [("T-CEN-01", "2026-12-01T09:00:00")],
        f"HTTP {r4.status_code}, lecturas={pares}",
    )

    resultados["PI-05"] = (None, "No automatizada: la exportación CSV se genera en el navegador "
                                 "(historico.js, función exportarCsv). Se verifica manualmente en la demo.")

    antes = len(client.get("/api/errores").get_json())
    r6 = client.post("/api/lecturas", json=_lectura("T-CEN-01", "abc", "2026-12-01T09:10:00"))
    despues = len(client.get("/api/errores").get_json())
    resultados["PI-06"] = (r6.status_code == 400 and despues == antes + 1,
                           f"HTTP {r6.status_code}, errores {antes}->{despues}")
    return resultados


def _contar_pytest(carpeta):
    salida = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(carpeta)],
        capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=600,
    )
    lineas = [linea for linea in salida.stdout.splitlines() if linea.strip()]
    resumen = lineas[-1] if lineas else "(sin salida)"
    pasadas = re.search(r"(\d+) passed", resumen)
    fallidas = re.search(r"(\d+) failed", resumen)
    return {
        "aprobadas": int(pasadas.group(1)) if pasadas else 0,
        "fallidas": int(fallidas.group(1)) if fallidas else 0,
        "linea": resumen,
    }


def recopilar_evidencia():
    """Runs PI, AUTO and pytest for real and returns the observed evidence."""
    tmp = Path(tempfile.mkdtemp(prefix="bookverse_plan_"))
    try:
        db_path = tmp / "plan.db"
        client = create_app(db_path).test_client()
        observados = _ejecutar_pi(client, db_path)
        client.post("/api/pruebas/automaticas")
        filas = client.get("/api/pruebas").get_json()
        resumen_auto = client.get("/api/pruebas/resumen").get_json()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    pi = []
    for codigo, descripcion, esperado in _seed_pi_cases():
        ok, obtenido = observados[codigo]
        pi.append({
            "codigo": codigo,
            "descripcion": descripcion,
            "pasos": PASOS_PI[codigo],
            "esperado": esperado,
            "obtenido": obtenido,
            "estado": ESTADO_MANUAL if ok is None else ("APROBADA" if ok else "ERROR"),
        })

    por_codigo = {fila["codigo"]: fila for fila in filas}
    auto = []
    for codigo, descripcion, esperado, _verificar in PRUEBAS_AUTOMATICAS:
        fila = por_codigo[codigo]
        auto.append({
            "codigo": codigo,
            "descripcion": descripcion,
            "esperado": esperado,
            "obtenido": fila["resultado_obtenido"],
            "estado": fila["estado"],
        })

    return {
        "pi": pi,
        "auto": auto,
        "resumen_auto": resumen_auto,
        "pytest": {
            "mvp": _contar_pytest(MVP / "tests"),
            "microcontrolador": _contar_pytest(MICRO / "tests"),
        },
    }


# ---------- Word helpers ----------

def _sombrear(elemento, relleno):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), relleno)
    elemento.append(shd)


def _run(par, texto, bold=False, italic=False, font=None, size=None, color=None):
    from docx.shared import Pt, RGBColor

    run = par.add_run(texto)
    run.bold = bold
    run.italic = italic
    if font:
        run.font.name = font
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    return run


def _parrafo(doc, texto="", bold=False, after=6):
    from docx.shared import Pt

    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(after)
    if texto:
        _run(par, texto, bold=bold)
    return par


def _vinetas(doc, items):
    from docx.shared import Pt

    for texto in items:
        par = doc.add_paragraph(style="List Bullet")
        par.paragraph_format.space_after = Pt(3)
        _run(par, texto)


def _nota(doc, texto):
    from docx.shared import Pt

    par = _parrafo(doc, after=8)
    par.paragraph_format.space_before = Pt(3)
    _run(par, texto, italic=True)
    _sombrear(par._p.get_or_add_pPr(), COLOR_NOTE)


def _tabla(doc, anchos, cabecera, filas):
    """Table with dark header and zebra rows. Widths in twips."""
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, Twips

    def celda(cell, texto, ancho, relleno, negrita=False, color=None, centro=False):
        cell.width = Twips(ancho)
        bordes = OxmlElement("w:tcBorders")
        for lado in ("top", "left", "bottom", "right"):
            el = OxmlElement(f"w:{lado}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:color"), COLOR_BORDER)
            bordes.append(el)
        cell._tc.get_or_add_tcPr().append(bordes)
        _sombrear(cell._tc.get_or_add_tcPr(), relleno)
        par = cell.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if centro else WD_ALIGN_PARAGRAPH.LEFT
        _run(par, str(texto), bold=negrita, color=color, size=9.5)

    tbl = doc.add_table(rows=1, cols=len(cabecera))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for col, ancho in zip(tbl.columns, anchos):
        col.width = Twips(ancho)
    for c, texto in enumerate(cabecera):
        celda(tbl.rows[0].cells[c], texto, anchos[c], COLOR_HEADER, negrita=True, color="FFFFFF", centro=True)
    for i, fila in enumerate(filas):
        cells = tbl.add_row().cells
        relleno = COLOR_ZEBRA if i % 2 else "FFFFFF"
        for c, texto in enumerate(fila):
            celda(cells[c], texto, anchos[c], relleno)
    for fila in tbl.rows:
        fila._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    return tbl


def _pie_de_pagina(doc, texto):
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    par = doc.sections[0].footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(par, texto, size=9)
    run = _run(par, "", size=9)
    for kind, value in (("begin", None), ("instr", "PAGE"), ("end", None)):
        if kind == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = value
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        run._r.append(el)


def _centrado(doc, texto, size, bold=False, color=None, before=0, after=0):
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(before)
    par.paragraph_format.space_after = Pt(after)
    _run(par, texto, bold=bold, size=size, color=color)


def _configurar(doc):
    from docx.shared import Cm, Pt, RGBColor

    seccion = doc.sections[0]
    seccion.page_width, seccion.page_height = Cm(21), Cm(29.7)
    for lado in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(seccion, lado, Cm(2.54))
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(11)
    for nombre, size, color, before, after in (("Heading 1", 16, COLOR_TITLE, 18, 8),
                                               ("Heading 2", 13, COLOR_HEADER, 12, 6)):
        estilo = doc.styles[nombre]
        estilo.font.name = FONT
        estilo.font.size = Pt(size)
        estilo.font.bold = True
        estilo.font.color.rgb = RGBColor.from_string(color)
        estilo.paragraph_format.space_before = Pt(before)
        estilo.paragraph_format.space_after = Pt(after)


# ---------- Document ----------

def construir(doc, evidencia):
    from docx.enum.text import WD_BREAK

    _configurar(doc)
    _pie_de_pagina(doc, "BookVerse - Plan de Pruebas de Integración - Etapa 3 Avance #4 - Página ")
    fecha = datetime.now().strftime("%d/%m/%Y")
    pi, auto, pytest_ = evidencia["pi"], evidencia["auto"], evidencia["pytest"]

    # Cover
    _centrado(doc, "Integración de Competencias 2", 16, bold=True, color=COLOR_TITLE, before=90, after=10)
    _centrado(doc, "Etapa 3 - Avance #4 (semana 15)", 14, color=COLOR_TITLE, after=30)
    _centrado(doc, "Plan de Pruebas de Integración", 22, bold=True, color=COLOR_HEADER, after=10)
    _centrado(doc, "Registro Histórico de Condiciones Ambientales - Proyecto BookVerse", 13, after=60)
    _tabla(doc, [3000, 6026], ["Dato", "Detalle"], [
        ["Integrantes", ", ".join(MEMBERS)],
        ["Fecha de ejecución", fecha],
        ["Sistema bajo prueba", "MVP Flask + SQLite (mvp/), microcontrolador ESP32 y simulador (microcontrolador/)"],
        ["Requerimientos", "Crear base de datos y Registro Histórico (Avance #4); RF-13 evaluación y ajuste"],
    ])
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # 1. Objective
    doc.add_heading("1. Objetivo", level=1)
    _parrafo(doc, "Verificar que el flujo completo del prototipo funciona de extremo a extremo: el microcontrolador "
                  "(o su simulador) envía lecturas a la API, la API las almacena en SQLite, la página de historial "
                  "las muestra con sus filtros y exportación, y el módulo RF-13 registra el resultado de cada prueba "
                  "junto con sus desviaciones y ajustes.")

    # 2. Scope
    doc.add_heading("2. Alcance", level=1)
    _parrafo(doc, "El plan cubre la cadena siguiente, en este orden:")
    _vinetas(doc, [
        "ESP32 o simulador (microcontrolador/): genera y envía lecturas de temperatura, humedad y conteo de personas.",
        "API REST (mvp/app.py): valida cada lectura, aplica umbrales y crea alertas.",
        "SQLite (mvp/schema.sql, seed.sql): guarda lecturas, alertas y errores de inserción.",
        "Página de historial (static/index.html, historico.js): filtros por sucursal, tipo y fechas, resumen, lecturas y exportación CSV.",
        "RF-13 (mvp/rf13.py, static/evaluacion.html): registro de pruebas, resultados, observaciones y ajustes.",
    ])
    _nota(doc, "Fuera de alcance: pruebas con hardware real (DHT22 y sensor de presencia), carga de red Wi-Fi "
               "y pruebas de seguridad. El microcontrolador se valida con su simulador; la compilación del sketch "
               "en el Arduino IDE y la prueba con hardware quedan pendientes, y no se mide su precisión física.")

    # 3. Environment
    doc.add_heading("3. Entorno de pruebas", level=1)
    _tabla(doc, [2600, 6426], ["Componente", "Versión o detalle"], [
        ["Sistema operativo", "Windows 11 Pro"],
        ["Python", "Entorno virtual del proyecto (venv/), biblioteca estándar para el simulador"],
        ["Flask / pytest", "Flask 3.1.3 / pytest 9.1.1"],
        ["Base de datos", "SQLite; cada ejecución usa una base temporal fuera del repositorio"],
        ["Navegador", "Microsoft Edge (capturas y pruebas manuales de la página)"],
        ["Datos de prueba", "seed.sql: 2 sucursales, 6 sensores y umbrales 18-24 °C, 40-60 % y 0-150 personas"],
    ])
    doc.add_paragraph()

    # 4. Entry / exit
    doc.add_heading("4. Criterios de entrada y de salida", level=1)
    doc.add_heading("4.1 Entrada", level=2)
    _vinetas(doc, [
        "El esquema (schema.sql) y los datos de ejemplo (seed.sql) se aplican sin error.",
        "La API responde en /api/sucursales y /api/sensores.",
        "Las suites pytest de mvp/tests y microcontrolador/tests se ejecutan.",
    ])
    doc.add_heading("4.2 Salida", level=2)
    _vinetas(doc, [
        "Todos los casos PI-01 a PI-06 y AUTO-01 a AUTO-05 están APROBADA, o su desviación está registrada en RF-13 con observación.",
        "Las suites pytest no tienen fallos.",
        "No quedan lecturas de prueba en la base de la aplicación (las pruebas automáticas usan una base propia).",
    ])

    # 5. Integration cases
    doc.add_heading("5. Casos de integración PI-01 a PI-06", level=1)
    _parrafo(doc, "Los casos son los mismos que se siembran en seed.sql. Los resultados de esta tabla son los "
                  "observados en la ejecución que generó este documento, sobre una base temporal. En la base de la "
                  "aplicación los casos quedan PENDIENTE hasta que se registre su resultado en RF-13.")
    _tabla(doc, [1200, 5226, 2600], ["Caso", "Descripción", "Estado observado"],
           [[c["codigo"], c["descripcion"], c["estado"]] for c in pi])
    doc.add_paragraph()
    for c in pi:
        doc.add_heading(f"5.{pi.index(c) + 1} {c['codigo']}", level=2)
        _tabla(doc, [2200, 6826], ["Campo", "Detalle"], [
            ["Descripción", c["descripcion"]],
            ["Pasos", c["pasos"]],
            ["Resultado esperado", c["esperado"]],
            ["Resultado obtenido", c["obtenido"]],
            ["Estado", c["estado"]],
        ])
        doc.add_paragraph()

    # 6. Automatic checks
    doc.add_heading("6. Pruebas automáticas AUTO-01 a AUTO-05", level=1)
    _parrafo(doc, "Las ejecuta el botón \"Ejecutar pruebas automáticas\" de la página RF-13 (POST /api/pruebas/automaticas). "
                  "Cada prueba corre contra una base temporal propia y su resultado se guarda como prueba de RF-13.")
    _tabla(doc, [1100, 3900, 2400, 1626], ["Caso", "Descripción", "Resultado esperado", "Estado"],
           [[a["codigo"], a["descripcion"], a["esperado"], a["estado"]] for a in auto])
    doc.add_paragraph()
    resumen = evidencia["resumen_auto"]
    _parrafo(doc, f"Resumen de la ejecución: {resumen['total']} pruebas registradas en RF-13, "
                  f"{resumen['aprobadas']} aprobadas, {resumen['desviaciones']} desviaciones, "
                  f"{resumen['errores']} errores.")

    # 7. Automated suites
    doc.add_heading("7. Suites pytest", level=1)
    _tabla(doc, [3000, 2000, 2000, 2026], ["Suite", "Aprobadas", "Fallidas", "Línea de resumen"], [
        ["mvp/tests (API, historial y RF-13)", pytest_["mvp"]["aprobadas"], pytest_["mvp"]["fallidas"], pytest_["mvp"]["linea"]],
        ["microcontrolador/tests (simulador)", pytest_["microcontrolador"]["aprobadas"],
         pytest_["microcontrolador"]["fallidas"], pytest_["microcontrolador"]["linea"]],
    ])
    doc.add_paragraph()
    total_ok = pytest_["mvp"]["aprobadas"] + pytest_["microcontrolador"]["aprobadas"]
    total_fail = pytest_["mvp"]["fallidas"] + pytest_["microcontrolador"]["fallidas"]
    _parrafo(doc, f"Total: {total_ok} pruebas aprobadas y {total_fail} fallidas. Comando: "
                  "venv/Scripts/python.exe -m pytest -q etapa3/semana15-avance4")

    # 8. Deviations
    doc.add_heading("8. Registro de desviaciones en RF-13", level=1)
    _parrafo(doc, "Cuando un caso no cumple lo esperado, se registra en la página de evaluación (RF-13) sin modificar el "
                  "caso original:")
    _vinetas(doc, [
        "PUT /api/pruebas/<id>/resultado con estado DESVIACION o ERROR, el resultado obtenido y una observación obligatoria.",
        "PUT /api/pruebas/<id>/ajuste con la mejora o corrección aplicada (solo para DESVIACION o ERROR).",
        "GET /api/pruebas/resumen muestra cuántas desviaciones y errores tienen ajuste registrado.",
    ])
    _nota(doc, "Un caso con ERROR persistente se escala a revisión técnica más profunda, según el enunciado de RF-13.")

    # 9. Conclusion
    doc.add_heading("9. Conclusión", level=1)
    _parrafo(doc, f"En la ejecución de este plan, {sum(1 for c in pi if c['estado'] == 'APROBADA')} de los "
                  f"{len(pi)} casos PI se aprobaron, {sum(1 for c in pi if c['estado'] == ESTADO_MANUAL)} requiere "
                  "verificación manual (exportación CSV), y "
                  f"{sum(1 for a in auto if a['estado'] == 'APROBADA')} de las {len(auto)} pruebas AUTO se aprobaron. "
                  "La verificación manual de PI-05 se realiza en la demostración con el navegador.")

    doc.save(OUTPUT)
    return OUTPUT


def main():
    from docx import Document

    evidencia = recopilar_evidencia()
    salida = construir(Document(), evidencia)
    print(f"[ÉXITO] Archivo '{salida.name}' generado correctamente.")


if __name__ == "__main__":
    main()
