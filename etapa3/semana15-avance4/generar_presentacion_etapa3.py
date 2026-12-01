"""Build the Etapa 3 project deck for the week 16 demonstration (python-pptx).

Usage (from the repo root): venv/Scripts/python.exe etapa3/semana15-avance4/generar_presentacion_etapa3.py

Inputs: capturas/*.png (see generar_capturas.py) and the test evidence from
generar_plan_pruebas.recopilar_evidencia(), so the results shown are observed at generation time.
Output: Presentacion_Etapa3_BookVerse.pptx. Layout approach follows semana11-evaluacion/generar_presentacion.py.
"""

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

import generar_plan_pruebas as plan

BASE = Path(__file__).resolve().parent
OUT = BASE / "Presentacion_Etapa3_BookVerse.pptx"
CAP = BASE / "capturas"

BERRY, INK, AMBER = "6D2E46", "2B2D42", "F2A541"
TINT, WHITE, MUTED, LINE = "F4EEF1", "FFFFFF", "5B5D6E", "D9CBD2"
HEAD, BODY = "Cambria", "Calibri"
SW, SH = 13.333, 7.5
MX = 0.6
CW = SW - 2 * MX
TOP = 1.75
BOTTOM = 7.0


def rgb(hex_):
    return RGBColor.from_string(hex_)


def estilo_texto(paragraph, runs, size, color, bold, font):
    for item in runs:
        texto, opts = (item, {}) if isinstance(item, str) else item
        run = paragraph.add_run()
        run.text = texto
        f = run.font
        f.name = opts.get("font", font)
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.color.rgb = rgb(opts.get("color", color))


def texto(slide, x, y, w, h, parrafos, nombre, size=16, color=INK, bold=False, font=BODY,
          align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, espacio=0):
    caja = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    caja.name = nombre
    marco = caja.text_frame
    marco.word_wrap = True
    marco.vertical_anchor = anchor
    marco.margin_left = marco.margin_right = marco.margin_top = marco.margin_bottom = 0
    if isinstance(parrafos, str):
        parrafos = [parrafos]
    for i, parrafo in enumerate(parrafos):
        par = marco.paragraphs[0] if i == 0 else marco.add_paragraph()
        par.alignment = align
        par.space_after = Pt(espacio)
        estilo_texto(par, [parrafo] if isinstance(parrafo, str) else parrafo, size, color, bold, font)
    return caja


def forma(slide, tipo, x, y, w, h, relleno, nombre, linea=None, radio=None):
    figura = slide.shapes.add_shape(tipo, Inches(x), Inches(y), Inches(w), Inches(h))
    figura.name = nombre
    figura.shadow.inherit = False
    if relleno is None:
        figura.fill.background()
    else:
        figura.fill.solid()
        figura.fill.fore_color.rgb = rgb(relleno)
    if linea:
        figura.line.color.rgb = rgb(linea)
        figura.line.width = Pt(1)
    else:
        figura.line.fill.background()
    if radio is not None and tipo == MSO_SHAPE.ROUNDED_RECTANGLE:
        figura.adjustments[0] = radio
    return figura


def tarjeta(slide, x, y, w, h, nombre, relleno=TINT):
    return forma(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, relleno, nombre, radio=0.06)


def circulo(slide, x, y, d, etiqueta, nombre, size=20):
    figura = forma(slide, MSO_SHAPE.OVAL, x, y, d, d, AMBER, nombre)
    marco = figura.text_frame
    marco.margin_left = marco.margin_right = marco.margin_top = marco.margin_bottom = 0
    marco.vertical_anchor = MSO_ANCHOR.MIDDLE
    par = marco.paragraphs[0]
    par.alignment = PP_ALIGN.CENTER
    estilo_texto(par, [etiqueta], size, INK, True, BODY)


def flecha(slide, x1, y1, x2, y2, nombre):
    conector = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conector.name = nombre
    conector.line.color.rgb = rgb(BERRY)
    conector.line.width = Pt(2)
    ln = conector.line._get_or_add_ln()
    from lxml import etree
    cola = etree.SubElement(ln, "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd")
    cola.set("type", "triangle")


def imagen_ajustada(slide, ruta, x, y, w, h, nombre):
    iw, ih = Image.open(ruta).size
    escala = min(w / iw, h / ih)
    pw, ph = iw * escala, ih * escala
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    imagen = slide.shapes.add_picture(str(ruta), Inches(px), Inches(py), Inches(pw), Inches(ph))
    imagen.name = nombre
    imagen.line.color.rgb = rgb(LINE)
    imagen.line.width = Pt(1)


def nueva_diapositiva(prs, numero, titulo):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    circulo(slide, MX, 0.55, 0.75, str(numero), "Numero de diapositiva")
    texto(slide, 1.6, 0.45, SW - 1.6 - MX, 0.95, titulo, "Titulo", size=34, bold=True, font=HEAD,
          anchor=MSO_ANCHOR.MIDDLE)
    return slide


def notas(slide, texto_notas):
    slide.notes_slide.notes_text_frame.text = texto_notas


def tabla(slide, x, y, w, filas, anchos, nombre, size=13):
    grafico = slide.shapes.add_table(len(filas), len(filas[0]), Inches(x), Inches(y), Inches(w),
                                     Inches(0.4 * len(filas)))
    grafico.name = nombre
    tbl = grafico.table
    for c, ancho in enumerate(anchos):
        tbl.columns[c].width = Inches(ancho)
    for r, fila in enumerate(filas):
        for c, valor in enumerate(fila):
            celda = tbl.cell(r, c)
            celda.fill.solid()
            celda.fill.fore_color.rgb = rgb(BERRY if r == 0 else (TINT if r % 2 else WHITE))
            celda.margin_left = celda.margin_right = Inches(0.08)
            marco = celda.text_frame
            marco.word_wrap = True
            par = marco.paragraphs[0]
            estilo_texto(par, [str(valor)], size, WHITE if r == 0 else INK, r == 0, BODY)


# ---------------------------------------------------------------- slides

def portada(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BERRY)
    forma(slide, MSO_SHAPE.RECTANGLE, 0, 5.9, SW, 0.08, AMBER, "Franja")
    texto(slide, MX, 1.2, CW, 0.5, "Integración de Competencias 2 - Etapa 3", "Asignatura", size=18, color=AMBER, bold=True)
    texto(slide, MX, 1.8, CW, 2.0, "BookVerse: Registro Histórico de Condiciones Ambientales",
          "Titulo principal", size=44, color=WHITE, bold=True, font=HEAD)
    texto(slide, MX, 3.9, CW, 0.9, "Prototipo web (MVP), microcontrolador, base de datos y evaluación RF-13 "
          "(semana 15 - Avance #4 y semana 16 - evaluación práctica)", "Subtitulo", size=18, color=WHITE)
    texto(slide, MX, 6.2, CW, 0.8, ["Bastián Andrade  ·  María Ojeda  ·  Maicol Ulloa"], "Equipo",
          size=16, color=WHITE)
    notas(slide, "Presentamos el prototipo del proyecto BookVerse para la evaluación práctica de la semana 16.")


def problema(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Caso y problema")
    texto(slide, MX, TOP, 6.0, 4.6, [
        "BookVerse maneja libros en sucursales y bodegas. Temperatura y humedad fuera de rango dañan el material.",
        "El conteo de personas en acceso permite dimensionar la atención y la seguridad.",
        "Hoy no hay un registro histórico consultable ni un criterio común para detectar desviaciones.",
        "Objetivo del avance: base de datos y registro histórico, con evaluación y ajuste del sistema.",
    ], "Problema", size=18, espacio=14)
    for i, (valor, etiqueta) in enumerate((("18-24 °C", "Temperatura normal"),
                                            ("40-60 %", "Humedad relativa normal"),
                                            ("0-150", "Personas por acceso"))):
        y = TOP + i * 1.5
        tarjeta(slide, 7.2, y, 5.5, 1.25, f"Umbral {i + 1}")
        texto(slide, 7.5, y + 0.2, 5.0, 0.6, valor, f"Valor {i + 1}", size=30, bold=True, font=HEAD, color=BERRY)
        texto(slide, 7.5, y + 0.8, 5.0, 0.35, etiqueta, f"Etiqueta {i + 1}", size=13, color=MUTED)
    notas(slide, "Los umbrales son los mismos de la webapp del RF-12, así la comparación es consistente.")


def requisitos(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Requerimientos funcionales RF-10 a RF-13")
    ancho = (CW - 0.6) / 4
    for i, (codigo, nombre, estado) in enumerate((
        ("RF-10", "Monitoreo de sensores", "Avance 1 (semana 12)"),
        ("RF-11", "Base de datos", "Avance 4: SQLite con esquema RF-11"),
        ("RF-12", "Informes operacionales", "Avance 3 (semana 14)"),
        ("RF-13", "Evaluación y ajuste", "Avance 4: módulo rf13.py"),
    )):
        x = MX + i * (ancho + 0.2)
        tarjeta(slide, x, TOP + 0.2, ancho, 3.9, f"Tarjeta {codigo}")
        texto(slide, x + 0.3, TOP + 0.5, ancho - 0.6, 0.6, codigo, f"Codigo {codigo}", size=28, bold=True,
              font=HEAD, color=BERRY)
        texto(slide, x + 0.3, TOP + 1.3, ancho - 0.6, 1.0, nombre, f"Nombre {codigo}", size=18, bold=True)
        texto(slide, x + 0.3, TOP + 2.5, ancho - 0.6, 1.2, estado, f"Estado {codigo}", size=14, color=MUTED)
    texto(slide, MX, 6.1, CW, 0.5,
          "RF-13 (caso): evaluar los resultados de las pruebas, identificar desviaciones, registrar observaciones y ajustes.",
          "Pie RF-13", size=14, color=MUTED)
    notas(slide, "Este avance implementa RF-11 y el registro histórico, y agrega RF-13 para cumplir la pauta de la semana 16.")


def arquitectura(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Arquitectura")
    cajas = [
        ("ESP32 / simulador", "Lecturas cada 60 s"),
        ("API Flask", "Validación, umbrales, alertas"),
        ("SQLite", "Esquema RF-11 traducido"),
        ("Página de historial", "Filtros, resumen, CSV"),
    ]
    ancho, alto, y = 2.6, 1.5, 2.6
    espacio = (CW - 4 * ancho) / 3
    for i, (titulo, detalle) in enumerate(cajas):
        x = MX + i * (ancho + espacio)
        tarjeta(slide, x, y, ancho, alto, f"Caja {i + 1}", relleno=TINT)
        texto(slide, x + 0.2, y + 0.25, ancho - 0.4, 0.5, titulo, f"Titulo caja {i + 1}", size=16, bold=True,
              color=BERRY, align=PP_ALIGN.CENTER)
        texto(slide, x + 0.2, y + 0.85, ancho - 0.4, 0.5, detalle, f"Detalle caja {i + 1}", size=12,
              color=MUTED, align=PP_ALIGN.CENTER)
        if i < 3:
            flecha(slide, x + ancho + 0.08, y + alto / 2, x + ancho + espacio - 0.08, y + alto / 2, f"Flecha {i + 1}")
    tarjeta(slide, MX + 2 * (ancho + espacio), 4.7, ancho, 1.3, "Caja RF-13", relleno=WHITE)
    forma(slide, MSO_SHAPE.ROUNDED_RECTANGLE, MX + 2 * (ancho + espacio), 4.7, ancho, 1.3, None, "Borde RF-13",
          linea=BERRY, radio=0.06)
    texto(slide, MX + 2 * (ancho + espacio) + 0.2, 4.9, ancho - 0.4, 0.9, ["Evaluación RF-13", "rf13.py y evaluacion.html"],
          "Texto RF-13", size=13, color=INK, align=PP_ALIGN.CENTER, espacio=2)
    flecha(slide, MX + 2 * (ancho + espacio) + ancho / 2, y + alto + 0.08,
           MX + 2 * (ancho + espacio) + ancho / 2, 4.62, "Flecha RF-13")
    texto(slide, MX, 6.3, CW, 0.5, "Un solo servidor Flask sirve la API y las dos páginas; los datos no salen del equipo.",
          "Pie arquitectura", size=14, color=MUTED)
    notas(slide, "El flujo va de izquierda a derecha: el dispositivo envía, la API valida y guarda, y la página consulta.")


def base_datos(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Base de datos")
    filas = [["Tabla", "Propósito"],
             ["sucursal / sensor", "Sucursales y sensores por tipo"],
             ["umbral", "Rango mínimo y máximo por sucursal y tipo"],
             ["lectura", "Valor y fecha y hora; UNIQUE (sensor, fecha y hora)"],
             ["alerta", "FUERA_DE_RANGO vinculada a la lectura"],
             ["error_insercion", "Registro de lecturas rechazadas"],
             ["prueba_funcionamiento", "Pruebas RF-13, resultados y ajustes"]]
    tabla(slide, MX, TOP, 8.0, filas, [2.8, 5.2], "Tabla de datos", size=14)
    texto(slide, 9.1, TOP, 3.6, 4.5, [
        [("Esquema RF-11", {"bold": True, "color": BERRY})],
        "Traducido de MySQL a SQLite: ENUM por CHECK y fecha ISO en texto.",
        [("Datos de ejemplo", {"bold": True, "color": BERRY})],
        "2 sucursales, 6 sensores y los umbrales de la webapp RF-12.",
    ], "Notas base de datos", size=15, espacio=10)
    notas(slide, "El script es mvp/schema.sql y los datos de ejemplo, mvp/seed.sql.")


def historial(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Registro histórico")
    imagen_ajustada(slide, CAP / "01_registro_historico.png", MX, TOP - 0.1, 8.4, 5.2, "Captura historial")
    texto(slide, 9.4, TOP, 3.4, 4.8, [
        [("Filtros: ", {"bold": True}), "sucursal, tipo, desde y hasta (hasta excluido)."],
        [("Rutas: ", {"bold": True}), "/api/lecturas, /api/historico/resumen, /api/alertas."],
        [("Exportación: ", {"bold": True}), "CSV desde el navegador."],
    ], "Notas historial", size=15, espacio=12)
    notas(slide, "Captura de la página tras la simulación de 24 ciclos con semilla 7.")


def microcontrolador(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Microcontrolador y simulador")
    tarjeta(slide, MX, TOP, 5.8, 4.6, "Tarjeta ESP32")
    texto(slide, MX + 0.4, TOP + 0.3, 5.0, 4.0, [
        [("ESP32 con DHT22 ", {"bold": True}), "(temperatura y humedad) y sensor de presencia (personas)."],
        [("Envío: ", {"bold": True}), "POST /api/lecturas cada 60 s, con reintentos ante errores de red."],
        [("Códigos: ", {"bold": True}), "201 guardado; 409 duplicado; 400 descartado."],
    ], "Texto ESP32", size=16, espacio=14)
    tarjeta(slide, 6.9, TOP, 5.8, 4.6, "Tarjeta simulador")
    texto(slide, 7.3, TOP + 0.3, 5.0, 4.0, [
        [("Simulador ", {"bold": True}), "en Python con biblioteca estándar, para la demo sin hardware."],
        [("Comando: ", {"bold": True}), "simulador.py --ciclos 24 --seed 7"],
        [("Resultado: ", {"bold": True}), "144 lecturas creadas, 0 rechazadas."],
    ], "Texto simulador", size=16, espacio=14)
    notas(slide, "El sketch requiere configurar SENSOR_ID_* con los IDs de seed.sql antes de cargarlo.")


def evaluacion(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Evaluación RF-13")
    imagen_ajustada(slide, CAP / "02_evaluacion_rf13.png", MX, TOP - 0.1, 8.4, 5.2, "Captura evaluación")
    texto(slide, 9.4, TOP, 3.4, 4.8, [
        [("Registro: ", {"bold": True}), "resultado, estado, observación y ajuste."],
        [("Desviación: ", {"bold": True}), "exige observación; ERROR persistente se escala."],
        [("Automáticas: ", {"bold": True}), "AUTO-01 a AUTO-05 en base temporal."],
    ], "Notas evaluación", size=15, espacio=12)
    notas(slide, "Captura de la página RF-13 después de ejecutar las pruebas automáticas.")


def resultados(prs, numero, evidencia):
    slide = nueva_diapositiva(prs, numero, "Pruebas y resultados")
    pytest_ = evidencia["pytest"]
    total = pytest_["mvp"]["aprobadas"] + pytest_["microcontrolador"]["aprobadas"]
    fallidas = pytest_["mvp"]["fallidas"] + pytest_["microcontrolador"]["fallidas"]
    pi_ok = sum(1 for c in evidencia["pi"] if c["estado"] == "APROBADA")
    auto_ok = sum(1 for a in evidencia["auto"] if a["estado"] == "APROBADA")
    tarjetas = (
        (f"{total}", f"pruebas pytest aprobadas ({fallidas} fallidas)"),
        (f"{pi_ok}/{len(evidencia['pi'])}", "casos de integración PI aprobados (PI-05 manual)"),
        (f"{auto_ok}/{len(evidencia['auto'])}", "pruebas automáticas AUTO aprobadas"),
    )
    ancho = (CW - 0.4) / 3
    for i, (valor, etiqueta) in enumerate(tarjetas):
        x = MX + i * (ancho + 0.2)
        tarjeta(slide, x, TOP, ancho, 1.9, f"Indicador {i + 1}")
        texto(slide, x + 0.3, TOP + 0.2, ancho - 0.6, 0.9, valor, f"Valor indicador {i + 1}", size=40, bold=True,
              font=HEAD, color=BERRY)
        texto(slide, x + 0.3, TOP + 1.1, ancho - 0.6, 0.7, etiqueta, f"Etiqueta indicador {i + 1}", size=13,
              color=MUTED)
    filas = [["Caso", "Descripción", "Estado"]]
    filas += [[a["codigo"], a["descripcion"], a["estado"]] for a in evidencia["auto"]]
    tabla(slide, MX, 4.0, CW, filas, [1.4, 9.0, 2.5], "Tabla AUTO", size=12)
    notas(slide, "Las cifras se obtienen al generar la presentación; PI-05 se verifica manualmente en la demo.")


def guion(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Guion de demostración")
    pasos = [
        "1. Iniciar el MVP: venv/Scripts/python.exe etapa3/semana15-avance4/mvp/app.py y abrir http://127.0.0.1:5000",
        "2. Cargar lecturas: venv/Scripts/python.exe etapa3/semana15-avance4/microcontrolador/simulador.py --ciclos 24 --seed 7",
        "3. Mostrar el historial: filtrar por sucursal, tipo y fechas; exportar CSV (PI-04 y PI-05).",
        "4. Enviar una lectura inválida con valor \"abc\" y mostrar la fila en Errores (PI-06).",
        "5. Abrir /static/evaluacion.html, ejecutar las pruebas automáticas y registrar un resultado y un ajuste.",
        "6. Ejecutar las pruebas: venv/Scripts/python.exe -m pytest -q etapa3/semana15-avance4",
    ]
    texto(slide, MX, TOP, CW, 4.9, pasos, "Pasos demo", size=17, espacio=12)
    notas(slide, "Si el hardware no está disponible, el simulador reemplaza al ESP32 sin cambiar la API.")


def cumplimiento(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Cumplimiento de la pauta semana 16")
    filas = [["Entregable de la pauta", "Dónde está"],
             ["Prototipo de Software (MVP)", "etapa3/semana15-avance4/mvp/"],
             ["Script de cada requerimiento", "mvp/app.py y mvp/rf13.py (RF-10 y RF-12 en avances previos)"],
             ["Script del microcontrolador", "microcontrolador/ (sketch y simulador)"],
             ["Script de la base de datos", "mvp/schema.sql y mvp/seed.sql"],
             ["Plan de pruebas de integración", "Plan_Pruebas_Integracion.docx"],
             ["Presentación del proyecto", "Esta presentación"]]
    tabla(slide, MX, TOP, CW, filas, [4.5, 7.7], "Tabla pauta", size=15)
    notas(slide, "Cada entregable de la pauta tiene una ubicación concreta en el repositorio.")


def conclusiones(prs, numero):
    slide = nueva_diapositiva(prs, numero, "Conclusiones")
    texto(slide, MX, TOP, CW, 4.8, [
        [("Operativo: ", {"bold": True}), "la base de datos, el registro histórico y RF-13 funcionan de extremo a extremo."],
        [("Verificado: ", {"bold": True}), "pruebas pytest, de integración y automáticas registradas en RF-13."],
        [("Pendiente: ", {"bold": True}), "verificación manual de la exportación CSV, prueba con el ESP32 real y "
                                          "configuración de los IDs de sensor del sketch."],
        [("Siguiente paso: ", {"bold": True}), "retroalimentación del docente y carga en el Aula Virtual."],
    ], "Conclusiones", size=20, espacio=18)
    notas(slide, "Gracias por su atención. Quedamos atentos a las preguntas.")


def main():
    evidencia = plan.recopilar_evidencia()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
    portada(prs)
    problema(prs, 2)
    requisitos(prs, 3)
    arquitectura(prs, 4)
    base_datos(prs, 5)
    historial(prs, 6)
    microcontrolador(prs, 7)
    evaluacion(prs, 8)
    resultados(prs, 9, evidencia)
    guion(prs, 10)
    cumplimiento(prs, 11)
    conclusiones(prs, 12)
    prs.core_properties.title = "BookVerse: Etapa 3, avance 4 y evaluación práctica semana 16"
    prs.core_properties.author = "Bastián Andrade, María Ojeda, Maicol Ulloa"
    prs.save(OUT)
    print(f"[ÉXITO] Archivo '{OUT.name}' generado con {len(prs.slides)} diapositivas.")


if __name__ == "__main__":
    main()
