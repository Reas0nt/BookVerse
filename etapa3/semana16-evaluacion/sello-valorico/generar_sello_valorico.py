"""Generate the Sello Valorico reflection report (Etapa 3, Semana 16, Actividad N°3.2) as a Word document.

Personal fields are placeholders: edit the constants below once, then rerun the script.
"""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Twips

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "Ficha_Sello_Valorico_Semana16.docx"
FONT = "Calibri"

# Personal data: edit once here.
STUDENT_NAME = "Bastián Andrade Zapata"
REPORT_DATE = "01/12/2026"
CAREER_CAMPUS = "Ingeniería en Informática / Sede Gamero"
SECTION_SCHEDULE = "Sección 1 / Diurna"

COLOR_TITLE = "2C3E50"
COLOR_HEADER = "34495E"
COLOR_ZEBRA = "ECF0F1"
COLOR_BORDER = "BDC3C7"
COLOR_NOTE = "FCF3CF"

PLACEHOLDER = "[Completar]"

doc = Document()


# ---------- Helpers ----------

def shade(element, fill):
    """Apply a background color to a paragraph (pPr) or table cell (tcPr)."""
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element.append(shd)


def add_run(par, text, bold=False, italic=False, size=None, color=None, highlight=False):
    run = par.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.name = FONT
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return run


def add_text_with_placeholders(par, text, bold=False, size=None):
    """Add text, highlighting every [Completar]-style placeholder in yellow."""
    chunks = text.split(PLACEHOLDER)
    for index, chunk in enumerate(chunks):
        if chunk:
            add_run(par, chunk, bold=bold, size=size)
        if index < len(chunks) - 1:
            add_run(par, PLACEHOLDER, bold=True, size=size, highlight=True)


def p(text="", bold=False, after=6, italic=False):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(after)
    if text:
        add_text_with_placeholders(par, text, bold=bold)
        if italic:
            for run in par.runs:
                run.italic = True
    return par


def h1(text):
    doc.add_heading(text, level=1)


def h2(text):
    doc.add_heading(text, level=2)


def bullet(text):
    par = doc.add_paragraph(style="List Bullet")
    par.paragraph_format.space_after = Pt(3)
    add_text_with_placeholders(par, text)
    return par


def note(text):
    """Highlighted box for drafting warnings."""
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(3)
    par.paragraph_format.space_after = Pt(8)
    add_run(par, text, bold=True, italic=True, size=10)
    shade(par._p.get_or_add_pPr(), COLOR_NOTE)


def set_cell_borders(cell):
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), COLOR_BORDER)
        borders.append(el)
    cell._tc.get_or_add_tcPr().append(borders)


def fill_cell(cell, text, width, fill, bold=False, color=None, center=False):
    cell.width = Twips(width)
    set_cell_borders(cell)
    shade(cell._tc.get_or_add_tcPr(), fill)
    paragraphs = text.split("\n")
    first = cell.paragraphs[0]
    for index, line in enumerate(paragraphs):
        par = first if index == 0 else cell.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        par.paragraph_format.space_after = Pt(3)
        if color:
            add_run(par, line, bold=bold, size=10, color=color)
        else:
            add_text_with_placeholders(par, line, bold=bold, size=10)


def table(widths, head, rows, first_col_bold=False):
    """Table with dark header, zebra rows and light borders. Widths in twips."""
    tbl = doc.add_table(rows=1, cols=len(head))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for col, width in zip(tbl.columns, widths):
        col.width = Twips(width)
    for c, text in enumerate(head):
        fill_cell(tbl.rows[0].cells[c], text, widths[c], COLOR_HEADER, bold=True, color="FFFFFF", center=True)
    for i, row in enumerate(rows):
        cells = tbl.add_row().cells
        fill = COLOR_ZEBRA if i % 2 else "FFFFFF"
        for c, text in enumerate(row):
            fill_cell(cells[c], text, widths[c], fill, bold=(first_col_bold and c == 0))
    for row in tbl.rows:  # keep each row on one page
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return tbl


def centered(text, size, bold=False, color=None, before=0, after=0):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(before)
    par.paragraph_format.space_after = Pt(after)
    add_run(par, text, bold=bold, size=size, color=color)


def add_page_number_footer(text):
    par = doc.sections[0].footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(par, text, size=9)
    run = add_run(par, "", size=9)
    for kind, value in (("begin", None), ("instr", "PAGE"), ("end", None)):
        if kind == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = value
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        run._r.append(el)


# ---------- Document setup ----------

section = doc.sections[0]
section.page_width, section.page_height = Cm(21), Cm(29.7)
for side in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
    setattr(section, side, Cm(2.54))

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(11)
for name, size, color, before, after in (("Heading 1", 15, COLOR_TITLE, 16, 6),
                                         ("Heading 2", 12, COLOR_HEADER, 10, 4)):
    style = doc.styles[name]
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(before)
    style.paragraph_format.space_after = Pt(after)

add_page_number_footer("Sello Valórico - Semana 16 - Página ")

# ---------- Title ----------

centered("Integración de Competencias II", 13, bold=True, color=COLOR_HEADER, after=2)
centered("Informe Reflexión Sello Valórico — Actividad N°3.2", 18, bold=True, color=COLOR_TITLE, after=2)
centered("Actividad individual · Semana 16 · Proyecto BookVerse (Etapa 3)", 10, color=COLOR_HEADER, after=10)

# ---------- Antecedentes ----------

h1("ANTECEDENTES GENERALES")
table([2600, 6426], ["Campo", "Detalle"], [
    ["Nombre completo", STUDENT_NAME],
    ["Fecha de observación (dd/mm/aaaa)", REPORT_DATE],
    ["Carrera / Sede", CAREER_CAMPUS],
    ["Sección / Jornada", SECTION_SCHEDULE],
    ["Competencia CE5N2",
     "Asistir en soluciones a problemáticas contextualizadas de la industria y/o sociedad, a través del "
     "prototipado, indagando y experimentando a través de tecnologías emergentes relacionadas a la industria 4.0."],
    ["Competencia CSVN2",
     "Aplicar los principios éticos de su profesión de acuerdo al rol que desempeña y su relación con los valores "
     "institucionales demostrando conciencia de que sus actos impactan en el clima laboral."],
    ["Desempeño Clave",
     "Reflexiona sobre los valores institucionales Tomistas, vinculándolos a su realidad personal y académica "
     "proyectándolos a su desempeño profesional futuro, por medio de la ficha metacognitiva e informe de reflexión."],
    ["Valores", "Fraternidad y Solidaridad / Excelencia y Esfuerzo"],
    ["Metodología activa", "Metodología de Caso (caso de la pauta)."],
], first_col_bold=True)

# ---------- 1. Valores institucionales ----------

h1("1. Identificación de los valores institucionales en el caso")
p("El caso describe a un equipo de desarrolladores que construye un prototipo web para monitorear el cultivo de "
  "orquídeas en invernadero. En él se identifican dos pares de valores institucionales: Fraternidad y Solidaridad, "
  "y Excelencia y Esfuerzo. A continuación se describe cada uno y se señala dónde aparece o falta en el caso.")

h2("1.1 Fraternidad y Solidaridad")
p("Características principales: reconocimiento de cada integrante como igual en dignidad y en aporte; disposición "
  "a compartir cargas y responsabilidades; comunicación abierta que permite que todos conozcan objetivos y su rol; "
  "y apoyo mutuo ante las dificultades.")
p("Presencia en el caso: el valor aparece ausente en varios pasajes. La jefatura asignó las tareas críticas a dos "
  "desarrolladores principales y dejó tareas menores a otros integrantes, quienes se sintieron subvalorados y "
  "menos motivados. Las disputas sobre la interfaz de usuario se volvieron personales y formaron bandos. "
  "Existe, en cambio, una base favorable: el equipo se conocía desde años de estudio y estaba motivado.")

h2("1.2 Excelencia y Esfuerzo")
p("Características principales: búsqueda de un trabajo bien hecho que cumpla su objetivo; planificación y "
  "verificación de lo que se entrega; perseverancia y compromiso con la calidad y el plazo; y disposición a "
  "mejorar a partir de la revisión.")
p("Presencia en el caso: el esfuerzo existe (las y los desarrolladores principales llegaron al agotamiento), pero "
  "no se traduce en excelencia porque no está ordenado por una planificación compartida. La interpretación "
  "incorrecta de los requisitos de los sensores produjo una configuración errónea; la falta de claridad generó "
  "trabajo duplicado y tareas importantes omitidas; y no se cumplieron las expectativas del cliente. La falta de "
  "sensores y de fondos es una condición externa, pero exigía gestionar el riesgo y comunicarlo a tiempo.")

# ---------- 2. Reflexión personal ----------

h1("2. Reflexión sobre mi realidad personal y académica")
p("Durante la Etapa 3 participé en un equipo de tres integrantes que desarrolló el prototipo web de monitoreo ambiental de BookVerse "
  "(temperatura, humedad y conteo de visitantes en sucursales y bodegas). Los avances documentados en el repositorio muestran una progresión: el modelo "
  "de clases y de arquitectura para el RF-10 (semana 12), el modelo de datos para el RF-11 con MySQL (semana 13), y "
  "el prototipo web con generación de informes para el RF-12 (semana 14).")
p("Relación con Fraternidad y Solidaridad: a diferencia del caso, en nuestro equipo cada integrante tuvo una "
  "responsabilidad clara desde el inicio: María Ojeda se encargó de la base de datos, Maikol Ulloa de las máquinas "
  "virtuales y las pruebas, y yo de la programación y la documentación. Al conocer cada uno su tarea, no hubo "
  "duplicidad de trabajo ni desacuerdos. Cuando una propuesta no convencía a alguien, la planteábamos como pregunta "
  "al grupo y solo se adoptaba si todos estaban de acuerdo. Esta forma de decidir, junto con la amistad que nos une, "
  "permitió que todos se sintieran escuchados y valorados, que es justamente lo que faltó en el equipo del caso.")
p("Relación con Excelencia y Esfuerzo: tras cada avance revisamos el trabajo antes de darlo por terminado. Por "
  "ejemplo, al revisar el modelo de datos del RF-11 detectamos que un reintento de inserción podía duplicar lecturas, "
  "por lo que agregamos una restricción de unicidad y ajustamos el registro de errores, aunque eso significó rehacer "
  "parte de lo que ya estaba listo. Asumí que entregar algo correcto vale más que entregarlo rápido.")
p("Proyección al desempeño profesional y al modelo de empleabilidad: el caso muestra que la competencia técnica no "
  "basta; un equipo necesita comunicación clara y un reparto equitativo para entregar valor. Como prácticas "
  "personales para mi desempeño futuro, me propongo: (a) explicitar responsabilidades por escrito antes de iniciar un "
  "trabajo; (b) revisar la carga de cada integrante en reuniones periódicas; y (c) verificar los requisitos con el "
  "cliente antes de programar. Estas prácticas se vinculan con las dimensiones de trabajo en equipo y responsabilidad "
  "del modelo de empleabilidad de la carrera (verificar la denominación exacta en el aula virtual).")

# ---------- 3. Acto moral ----------

h1("3. Análisis del acto moral: objeto, fin y circunstancias")
p("El hecho central del caso es la forma en que la jefatura del proyecto distribuyó las tareas críticas y comunicó "
  "objetivos y responsabilidades. Se analiza según la estructura del documento de apoyo «Moralidad de los actos "
  "humanos», del aula virtual de la Etapa 3.")

table([1900, 3500, 3626], ["Elementos del Acto Moral", "Identificación en el caso",
                           "Fundamentación en relación con la lectura y videos (aula virtual, etapa 3)"], [
    ["Objeto",
     "¿Qué se ha hecho? La jefatura asignó la mayoría de las tareas críticas a dos desarrolladores y no comunicó con "
     "claridad objetivos, expectativas ni responsabilidades por fase. Es un acto de organización del trabajo que reparte "
     "cargas de forma desigual y omite información necesaria.\n"
     "Valoración del objeto: malo (contrario a la justicia y la fraternidad).",
     "El objeto es la acción misma considerada en su dimensión ética, aquello a lo que la acción tiende por su propia "
     "naturaleza, y no la cosa material ni el acto exterior aislado. Se pregunta «¿qué se ha hecho?». Si el objeto es "
     "malo, el acto no queda justificado por su fin ni por las circunstancias. Repartir cargas de manera desigual y "
     "omitir expectativas contraría la fraternidad y la justicia debida a cada integrante."],
    ["Fin",
     "¿Para qué? La finalidad aparente es entregar el prototipo con rapidez, apoyándose en los desarrolladores más "
     "fuertes. El caso no registra la intención real de la jefatura; esta lectura es una inferencia a partir de la "
     "decisión de asignación.\n"
     "Valoración del fin: bueno (legítimo); no rectifica el objeto.",
     "El fin es lo que mueve al agente y puede coincidir o no con el objeto. Un fin bueno no justifica un objeto malo: "
     "«no podemos justificar una acción por las supuestas buenas intenciones». Además, un acto bueno puede ver empañada "
     "su bondad por un mal fin. Cumplir el plazo es legítimo, pero la forma de lograrlo ignora la equidad y no "
     "rectifica el acto."],
    ["Circunstancias",
     "Quién: la jefatura y dos desarrolladores principales, frente al resto del equipo, sin experiencia laboral. "
     "Cuándo: al inicio del desarrollo. Dónde: un equipo que se comunicaba por correo y mensajes esporádicos, sin canal "
     "centralizado ni reuniones regulares. Con qué medios: sensores no disponibles y fondos insuficientes. Cuántas veces: "
     "la falta de claridad se repitió en varias fases.\n"
     "Efecto: la inexperiencia y la falta de recursos atenúan parcialmente la responsabilidad. La falta de comunicación, "
     "en cambio, no depende de los recursos y no recibe esa atenuación.",
     "Las circunstancias son accidentales al acto, pero modifican su calidad ética: pueden aumentar o disminuir la "
     "gravedad, aunque nunca convierten en buena una acción mala en sí misma. El ejemplo de quien roba por extrema "
     "necesidad lo ilustra: el acto sigue siendo malo, pero la responsabilidad se atenúa. Las preguntas del texto (quién, "
     "cuándo, dónde, con qué medios, con qué frecuencia) ordenan este análisis."],
    ["Valoración final del acto",
     "NEGATIVA.\n"
     "El objeto es malo; el fin es bueno, pero no lo justifica; las circunstancias atenúan la "
     "responsabilidad sin cambiar la valoración. Falla el objeto, por lo que el acto no es totalmente bueno.",
     "Norma general del texto: «para que una acción sea totalmente buena, deben serlo cada uno de ellos» (objeto, fin y "
     "circunstancias). Basta que el objeto sea malo para que el acto no pueda valorarse positivamente, aunque el "
     "fin y algunas circunstancias sean favorables."],
])

p("Relación con las fases del acto voluntario. La intención del fin existía: entregar el prototipo. La deliberación "
  "fue insuficiente, porque no se examinaron alternativas de reparto equitativo ni se sopesaron las razones y las "
  "consecuencias para el equipo. La decisión se tomó sin ese examen y la ejecución, con tareas duplicadas y omitidas, "
  "mostró sus efectos. El texto advierte que la falta de deliberación, de decisión y de ejecución vuelve el acto menos "
  "voluntario y menos libre. Por eso la falla se ubica en la deliberación, y su corrección es reflexionar antes y "
  "después de actuar.")

# ---------- 4. Conclusión ----------

h1("4. Conclusión")
p("El análisis muestra que los valores de Fraternidad y Solidaridad, y de Excelencia y Esfuerzo, no se sostienen solo "
  "con buena intención ni con esfuerzo individual: requieren un reparto justo, una comunicación clara y una planificación "
  "compartida. La valoración moral del acto de la jefatura es negativa, y la reflexión personal me lleva a practicar "
  "esas exigencias en mi propio trabajo en equipo.")

p("Fuentes: Pauta Informe Reflexión Sello Valórico (Semana 16); documento de apoyo «Moralidad de los actos humanos» "
  "(Persona y Sentido, sesión 9, con referencia a Santo Tomás de Aquino); documentos de avance de la Etapa 3 del "
  "proyecto BookVerse.", italic=True)

doc.save(OUTPUT)
print(f"Saved {OUTPUT}")
