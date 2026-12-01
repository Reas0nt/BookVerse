"""Generate the Matriz de Inducción (CEMN2, Semana 16) as a Word document.

Covers two rubric criteria of the Etapa 3 evaluation:
- CEMH2CR3 Aprendizaje Permanente (self-management, responsibility, decision analysis)
- CEMH2CR4 Innovación (skills and attitudes, their level and practical use)

The official guideline for this matrix was not available; the content is built
from the rubric and from the Santo Tomás innovation guidelines (Orientaciones_Innovacion.pdf).
"""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Twips

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "Matriz_Induccion_Semana16.docx"
FONT = "Calibri"

# Personal fields: fill in before delivery.
FULL_NAME = "Bastián Andrade Zapata"
DATE = "01/12/2026"
CAMPUS = "Ingeniería en Informática / Sede Gamero"
SECTION = "Sección 1 / Diurna"

SUBJECT = "Integración de Competencias II"
COMPETENCY = (
    "CEMN2: Trabajar colaborativamente en la adaptación o generación de soluciones a "
    "problemas propios de su área de especialización, considerando parámetros establecidos "
    "y la innovación para la optimización de procesos, productos o servicios con iniciativa "
    "y autonomía, desde la perspectiva de la ética y las competencias de sello valórico "
    "institucionales."
)

COLOR_TITLE = "2C3E50"
COLOR_HEADER = "34495E"
COLOR_ZEBRA = "ECF0F1"
COLOR_BORDER = "BDC3C7"
COLOR_NOTE = "FCF3CF"
COLOR_COMPETENCY = "EAF2F8"
TABLE_WIDTH = 9000  # twips, about 15.9 cm of text width

doc = Document()


# ---------- Helpers ----------

def shade(element, fill):
    """Apply a background color to a paragraph (pPr) or table cell (tcPr)."""
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element.append(shd)


def add_run(par, text, bold=False, italic=False, size=None, color=None):
    run = par.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.name = FONT
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    return run


def p(text="", bold=False, italic=False, after=6):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(after)
    if text:
        add_run(par, text, bold=bold, italic=italic)
    return par


def bullet(text):
    par = doc.add_paragraph(style="List Bullet")
    par.paragraph_format.space_after = Pt(3)
    add_run(par, text)
    return par


def h1(text):
    doc.add_heading(text, level=1)


def h2(text):
    doc.add_heading(text, level=2)


def note(text):
    par = p(after=8)
    par.paragraph_format.space_before = Pt(3)
    add_run(par, text, italic=True)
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
    par = cell.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    add_run(par, str(text), bold=bold, color=color, size=10)


def table(widths, head, rows):
    """Table with dark header, zebra rows and light borders. Widths in twips."""
    tbl = doc.add_table(rows=1, cols=len(head))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for col, width in zip(tbl.columns, widths):
        col.width = Twips(width)
    for c, text in enumerate(head):
        fill_cell(tbl.rows[0].cells[c], text, widths[c], COLOR_HEADER,
                  bold=True, color="FFFFFF", center=True)
    for i, row in enumerate(rows):
        cells = tbl.add_row().cells
        fill = COLOR_ZEBRA if i % 2 else "FFFFFF"
        for c, text in enumerate(row):
            fill_cell(cells[c], text, widths[c], fill)
    for row in tbl.rows:  # keep each row on one page
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    p(after=4)
    return tbl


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
normal.font.size = Pt(10.5)
for name, size, color, before, after in (("Heading 1", 14, COLOR_TITLE, 14, 6),
                                         ("Heading 2", 11.5, COLOR_HEADER, 10, 4)):
    style = doc.styles[name]
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(before)
    style.paragraph_format.space_after = Pt(after)

add_page_number_footer("Matriz de Inducción: Aprendizaje Permanente e Innovación | Página ")

# ---------- Title block ----------

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.paragraph_format.space_after = Pt(2)
add_run(title, "Matriz de Inducción — Empleabilidad: Aprendizaje Permanente e Innovación",
        bold=True, size=16, color=COLOR_TITLE)

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.paragraph_format.space_after = Pt(10)
add_run(subtitle, f"Asignatura: {SUBJECT}", size=11, color=COLOR_HEADER)

comp = p(after=10)
add_run(comp, COMPETENCY, italic=True, size=10)
shade(comp._p.get_or_add_pPr(), COLOR_COMPETENCY)

h2("Antecedentes generales")
table(
    [3000, 6000],
    ["Campo", "Información"],
    [
        ["Nombre completo", FULL_NAME],
        ["Fecha", DATE],
        ["Carrera / Sede", CAMPUS],
        ["Sección / Jornada", SECTION],
    ],
)

p("El presente documento reúne mi reflexión individual sobre el proceso de aprendizaje "
  "permanente y la innovación desarrollados durante el proyecto de Etapa 3: el sistema de "
  "monitoreo ambiental (sensores de temperatura, humedad y conteo de personas) y el "
  "prototipo web de generación de informes RF-12. Las evidencias provienen del historial "
  "de tareas del proyecto (odd/tasks) y del registro de cambios del repositorio.")

# ---------- Matriz 1: Aprendizaje permanente ----------

h1("Matriz 1: Aprendizaje permanente")

h2("a) Autogestión de recursos personales durante la asignatura")
table(
    [2300, 3500, 3200],
    ["Recurso", "Cómo lo gestioné", "Evidencia"],
    [
        ["Tiempo y avance",
         "Dividí cada avance en tareas con identificador, plazo de entrega y estado, "
         "y actualicé el estado al terminar cada una.",
         "Archivos odd/tasks/etapa3-avance1.md, etapa3-avance2.md y etapa3-avance3.md "
         "(sección Tasks)."],
        ["Herramientas y control de cambios",
         "Trabajé con control de versiones en una rama por avance y registré cada entrega "
         "como commit con mensaje convencional.",
         "Historial de Git: commits 742a28f, 12718ae y dec9da0."],
        ["Estudio y verificación",
         "Antes de dar por terminado un cambio, ejecuté las pruebas del proyecto "
         "(pytest para la lógica Python y node --test para el prototipo web).",
         "Registros de la tarea de avance 3: 19 pruebas de node en verde y 46 de pytest."],
        ["Fuentes",
         "Usé las pautas oficiales del curso y el documento de orientaciones de innovación "
         "como referencia para los criterios de cada entregable.",
         "Carpeta etapa3/docs y el documento de orientaciones de innovación."],
    ],
)

h2("b) Asunción de responsabilidades y riesgos asociados")
table(
    [2600, 3300, 3100],
    ["Responsabilidad asumida", "Riesgo asociado", "Cómo lo abordé"],
    [
        ["Garantizar que los informes se generen desde el código y no a mano",
         "Que una edición manual deje el informe desalineado con el código.",
         "Regeneré cada informe con su script y verifiqué el resultado con "
         "empaquetar_entregables.py."],
        ["Diseñar la persistencia de lecturas del sistema (RF-11)",
         "Pérdida de datos o duplicados si un reintento de inserción falla a mitad de camino.",
         "Agregué una restricción UNIQUE sobre sensor y fecha-hora, y desacoplé el registro de "
         "errores de la clave foránea (commit 5bbac46)."],
        ["Entregar el prototipo web con datos de prueba, al no disponer de sensores reales",
         "Que los resultados simulados se presenten como mediciones reales.",
         "El botón \"Simular lecturas\" está documentado en el README del prototipo, para "
         "distinguir estos datos de mediciones reales."],
        ["Aceptar la revisión externa del código",
         "Que observaciones no resueltas queden como deuda en la entrega.",
         "Registré los hallazgos del avance 2 y los corregí en un commit posterior "
         "(T4, 5bbac46)."],
    ],
)

h2("c) Situación de decisión difícil")
p("Situación: en la etapa de avance 2 debí decidir cómo tratar un fallo al insertar una "
  "lectura de sensor en la base de datos (flujo de excepción del requisito RF-11: registrar "
  "el error y reintentar). La tensión era entre recuperar el dato, que implica reintentar, y "
  "evitar duplicados si el primer intento sí había llegado a guardarse.")
table(
    [2200, 3400, 3400],
    ["Alternativa", "Ventajas", "Desventajas"],
    [
        ["A. Reintentar la inserción sin restricciones adicionales",
         "Implementación inmediata y sin cambios en el modelo de datos.",
         "Un reintento tras un fallo parcial puede duplicar lecturas, con sesgo en promedios "
         "y alertas."],
        ["B. Registrar el error y no reintentar",
         "Evita duplicados y simplifica el código.",
         "Se pierde la lectura del sensor, lo que contradice el flujo de excepción pedido."],
        ["C. Reintentar con clave única sobre sensor y fecha-hora, y registro de errores",
         "El reintento es idempotente: una segunda inserción de la misma lectura no crea "
         "duplicados.",
         "Exige ajustar el esquema y el código de inserción, con más trabajo de revisión."],
    ],
)
p("Decisión: elegí la alternativa C. Justificación: es la única que conserva el dato y "
  "mantiene la integridad de la base, consistente con la regla que el prototipo web aplica "
  "al rechazar lecturas duplicadas (sensor + fecha-hora). La revisión del avance 2 había "
  "dejado este punto como observación pendiente, y lo corregí en el commit 5bbac46.")

# ---------- Matriz 2: Innovación ----------

h1("Matriz 2: Innovación")
p("Las habilidades y actitudes se toman del modelo CENTRIM de Santo Tomás, organizado en tres "
  "niveles: Nivel 1, Búsqueda y Exploración; Nivel 2, Compromiso y Realización; y Nivel 3, "
  "Optimización. Se presentan cinco de las seis, con su nivel y un ejemplo del proyecto.")
table(
    [2200, 1500, 3300, 2000],
    ["Habilidad/Actitud", "Nivel (CENTRIM 1-3)", "Cómo la puse en práctica en el proyecto", "Evidencia"],
    [
        ["Actitud de descubrimiento creativo", "1",
         "Elegí los formatos de descarga del informe RF-12: CSV y JSON, y también imprimir o "
         "guardar como PDF, para que los resultados sirvieran fuera de la pantalla.",
         "README del prototipo (etapa3/semana14-avance3/webapp/README.md), paso 4 y sección de "
         "salidas."],
        ["Habilidad para identificar oportunidades", "1",
         "Detecté que no había sensores físicos disponibles y propuse simular lecturas horarias "
         "para probar el flujo completo de RF-12, incluido el informe parcial.",
         "Botón \"Simular lecturas\" en etapa3/semana14-avance3/webapp/README.md."],
        ["Actitud de orientación a resultados", "2",
         "Decidí que el prototipo web guardara los datos en localStorage del navegador, sin "
         "backend, con la forma de las tablas RF-11, y dejé la conexión a MySQL para una etapa "
         "posterior mediante un almacenamiento inyectable.",
         "README del prototipo (sección de almacenamiento) y js/storage.js en el mismo directorio."],
        ["Habilidad para influenciar a grupos de interés", "2",
         "Como responsable de programación y documentación, integré en cada informe el trabajo de "
         "María Ojeda (base de datos) y Maicol Ulloa (máquinas virtuales y pruebas). Las decisiones "
         "se tomaban en grupo y solo se adoptaban con el acuerdo de todos, lo que mantuvo el "
         "compromiso del equipo con el proyecto.",
         "MEMBERS en etapa3/semana14-avance3/generar_informe_semana14.py."],
        ["Habilidad para evaluar el valor creado", "3",
         "Evalué costo/beneficio de la alternativa C de la Matriz 1: el costo fue el trabajo "
         "extra de cambiar el esquema y revisar la inserción; el beneficio, la integridad de "
         "los datos y reintentos sin duplicados. Verifiqué también que el informe distingue "
         "entre estado COMPLETO y PARCIAL.",
         "Capturas de la tarea L4 de avance 3: informe completo con 14 alertas y "
         "informe parcial con solo temperatura."],
    ],
)

h2("Nivel de Matriz de Empleabilidad que me autoasigno")
p("Me autoasigno el Nivel 2 (semestres III y IV): Creativo/a al desarrollar una propuesta de "
  "valor innovadora a nivel de proceso, producto y/o servicio. Fundamento: detecté "
  "oportunidades a partir de un requisito real del proyecto, propuse un prototipo funcional "
  "(el sistema de monitoreo y el informe RF-12) con herramientas tecnológicas, verifiqué su "
  "funcionamiento con pruebas automatizadas y comuniqué los resultados en informes "
  "regenerables. Aún no evalúo la propuesta con usuarios reales, por lo que no me sitúo en el "
  "Nivel 3.")

h2("Metas de desarrollo personal")
bullet("Meta 1: antes de decidir una solución, documentar al menos dos alternativas con sus "
       "ventajas y desventajas, como en el análisis de la Matriz 1.")
bullet("Meta 2: validar el prototipo con una persona ajena al proyecto (prueba de usuario) "
       "antes de la entrega final, para avanzar hacia el Nivel 3.")
bullet("Meta 3: registrar en cada tarea del proyecto la evidencia de verificación (comando "
       "y resultado), y no solo el estado de la tarea.")

# ---------- Conclusión ----------

h1("Conclusión")
p("El proyecto me permitió gestionar mis recursos con una estructura clara de tareas, asumir "
  "responsabilidades técnicas con sus riesgos y tomar decisiones documentadas, como el manejo "
  "de los fallos de inserción en RF-11. En innovación, mi mayor fortaleza fue transformar un "
  "requisito en un prototipo verificable; mi principal desafío es validar esa propuesta con "
  "personas ajenas al equipo.")


doc.save(OUTPUT)
print(f"Saved: {OUTPUT}")
