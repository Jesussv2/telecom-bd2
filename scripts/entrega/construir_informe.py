"""Genera informe y modelos desde el esquema implementado y las evidencias locales."""

import argparse
import html
import json
import os
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from app.runtime import font_files
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, landscape

ROOT = Path(__file__).resolve().parents[2]
TEAM = json.loads(Path(__file__).with_name("equipo.json").read_text(encoding="utf-8"))
OUT = Path(
    os.environ.get("TELECOM_DELIVERY_DIR", str(ROOT / "output" / ("entrega_" + TEAM["edition"])))
).resolve()
if not OUT.is_relative_to(ROOT / "output"):
    raise ValueError("La entrega debe quedar dentro de output.")
FIG = OUT / "diagramas"
FIG.mkdir(parents=True, exist_ok=True)
D = json.loads((Path(__file__).with_name("datos_modelo.json")).read_text(encoding="utf-8"))
NAVY = "#13354b"
TEAL = "#087f7a"
GRAY = "#516675"
FONT, BOLD = map(str, font_files())
SOURCES = [
    (
        "S1",
        "OSIPTEL",
        "Líneas móviles al cierre de 2025",
        "27 febrero 2026",
        "https://www.osiptel.gob.pe/portal-del-usuario/noticias/osiptel-cu%C3%A1ntas-l%C3%ADneas-m%C3%B3viles-hay-en-per%C3%BA-al-cierre-de-2025/",
    ),
    (
        "S2",
        "OSIPTEL",
        "Checa tu señal",
        "información reportada al segundo trimestre de 2026",
        "https://checatusenal.osiptel.gob.pe/",
    ),
    (
        "S3",
        "ETSI y 3GPP",
        "TS 138 401 V17.5.0 NG RAN Architecture description",
        "julio 2023",
        "https://www.etsi.org/deliver/etsi_ts/138400_138499/138401/17.05.00_60/ts_138401v170500p.pdf",
    ),
    (
        "S4",
        "Oracle",
        "Data Integrity",
        "consulta 9 noviembre 2026",
        "https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-integrity.html",
    ),
    (
        "S5",
        "MongoDB",
        "Data Modeling",
        "consulta 9 noviembre 2026",
        "https://www.mongodb.com/docs/manual/data-modeling/",
    ),
    (
        "S6",
        "MongoDB",
        "Schema Validation",
        "consulta 9 noviembre 2026",
        "https://www.mongodb.com/docs/manual/core/schema-validation/",
    ),
    (
        "S7",
        "MongoDB",
        "Atomicity and Transactions",
        "consulta 9 noviembre 2026",
        "https://www.mongodb.com/docs/manual/core/write-operations-atomicity/",
    ),
    (
        "S8",
        "Oracle",
        "DBMS DATAPUMP",
        "consulta 9 noviembre 2026",
        "https://docs.oracle.com/en/database/oracle/oracle-database/26/arpls/DBMS_DATAPUMP.html",
    ),
    (
        "S9",
        "MongoDB",
        "mongodump y mongorestore",
        "consulta 9 noviembre 2026",
        "https://www.mongodb.com/docs/database-tools/mongorestore/",
    ),
    (
        "S10",
        "INEI",
        "Sistema de consulta de códigos estandarizados",
        "catálogo UBIGEO 2026 descargado 4 noviembre 2026",
        "https://webapp.inei.gob.pe:8443/sisconcode/main.htm",
    ),
]


class Diagram:
    def __init__(self, name, title, w=2400, h=1700):
        self.name = name
        self.w = w
        self.h = h
        self.im = Image.new("RGB", (w, h), "white")
        self.d = ImageDraw.Draw(self.im)
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/>'
        ]
        self.text(65, 35, title, 42, True)
        legend = (
            "Elaboración propia. PK clave primaria; FK referencia Oracle; UQ unicidad."
            if name in ("03_ER_negocio", "05_auxiliares", "06_identidades")
            else "Elaboración propia. Esquema del prototipo académico con datos sintéticos."
        )
        self.text(65, h - 55, legend, 21)

    def text(self, x, y, t, size=25, b=False, color=NAVY):
        f = ImageFont.truetype(BOLD if b else FONT, size)
        self.d.text((x, y), t, font=f, fill=color)
        self.svg.append(
            f'<text x="{x}" y="{y + size * 0.88}" font-family="Arial" font-size="{size}" font-weight="{700 if b else 400}" fill="{color}">{html.escape(t)}</text>'
        )

    def line(self, points, dash=False, color=TEAL):
        if dash:
            for a, b in zip(points, points[1:]):
                length = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
                for j in range(0, int(length), 18):

                    def q(v):
                        return (
                            a[0] + (b[0] - a[0]) * v / length,
                            a[1] + (b[1] - a[1]) * v / length,
                        )

                    self.d.line([q(j), q(min(j + 10, length))], fill=color, width=4)
        else:
            self.d.line(points, fill=color, width=4)
        self.svg.append(
            '<polyline points="'
            + " ".join(f"{x},{y}" for x, y in points)
            + f'" fill="none" stroke="{color}" stroke-width="4"'
            + (' stroke-dasharray="10 8"' if dash else "")
            + "/>"
        )

    def box(self, x, y, w, title, lines, size=24):
        font = ImageFont.truetype(FONT, size)
        wrapped = []
        for line in lines:
            current = ""
            for word in line.split():
                candidate = (current + " " + word).strip()
                if current and font.getlength(candidate) > w - 36:
                    wrapped.append(current)
                    current = word
                else:
                    current = candidate
            wrapped.append(current)
        lines = wrapped
        bar = max(55, size + 28)
        start = bar + 18
        h = start + len(lines) * (size + 9) + 18
        self.d.rectangle((x, y, x + w, y + h), fill="white", outline=NAVY, width=3)
        self.d.rectangle((x, y, x + w, y + bar), fill=NAVY)
        self.svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="white" stroke="{NAVY}" stroke-width="3"/><rect x="{x}" y="{y}" width="{w}" height="{bar}" fill="{NAVY}"/>'
        )
        self.text(x + 18, y + 12, title, size + 2, True, "#ffffff")
        for i, t in enumerate(lines):
            self.text(x + 18, y + start + i * (size + 9), t, size)
        return (x, y, w, h)

    def save(self):
        self.im.save(FIG / (self.name + ".png"))
        (FIG / (self.name + ".svg")).write_text("".join(self.svg) + "</svg>", encoding="utf-8")


def models_pdf():
    c = canvas.Canvas(str(OUT / "Modelos_y_mapas.pdf"), pagesize=landscape(A3))
    c.setTitle("Plataforma de Operaciones de Telecomunicaciones — Modelos y Mapas")
    c.setAuthor("Jesús Cordova Cornejo; Fabrizio Castillo Jorge")
    w, h = landscape(A3)
    for name in [
        "01_contexto",
        "02_red",
        "03_ER_negocio",
        "04_documentos",
        "05_auxiliares",
        "06_identidades",
        "07_arquitectura",
    ]:
        im = Image.open(FIG / (name + ".png"))
        iw, ih = im.size
        scale = min((w - 50) / iw, (h - 50) / ih)
        c.drawImage(
            str(FIG / (name + ".png")),
            (w - iw * scale) / 2,
            (h - ih * scale) / 2,
            iw * scale,
            ih * scale,
        )
        c.showPage()
    c.save()


def render_mermaid_if_available():
    script = Path(__file__).with_name("renderizar_mermaid.cjs")
    if not script.is_file():
        return False
    env = dict(os.environ, TELECOM_DELIVERY_DIR=str(OUT))
    proc = subprocess.run(["node", str(script)], cwd=ROOT, env=env, capture_output=True, text=True)
    return proc.returncode == 0


def diagrams():
    if render_mermaid_if_available():
        models_pdf()
        return
    q = Diagram("01_contexto", "Procesos de una operadora y datos asociados", 2400, 1250)
    boxes = [
        (
            80,
            200,
            "Contratación",
            ["Cliente y documento", "Plan y precio pactado", "Contrato y línea activa"],
        ),
        (
            870,
            200,
            "Prestación del servicio",
            ["Estación y antenas", "Equipos instalados", "Consumo y conexiones"],
        ),
        (
            1660,
            200,
            "Atención y resolución",
            ["Solicitud del abonado", "Diagnóstico y acciones", "Cierre y evidencia"],
        ),
    ]
    for x, y, t, ls in boxes:
        q.box(x, y, 650, t, ls, 40)
    q.line([(730, 320), (870, 320)])
    q.line([(1520, 320), (1660, 320)])
    q.line([(405, 500), (405, 710)])
    q.line([(1195, 500), (1195, 605), (605, 605), (605, 710)], dash=True)
    q.line([(1195, 500), (1195, 605), (1795, 605), (1795, 710)])
    q.line([(1985, 500), (1985, 710)])
    q.box(
        140,
        710,
        930,
        "Datos comerciales en Oracle",
        [
            "Clientes, planes, contratos y líneas",
            "Pagos y solicitudes de atención",
            "Claves y restricciones declarativas",
        ],
        40,
    )
    q.box(
        1330,
        710,
        930,
        "Historial técnico en MongoDB",
        [
            "Consumos, señal, conexiones y eventos",
            "Logs y reportes con documentos anidados",
            "Referencias lógicas a recursos Oracle",
        ],
        40,
    )
    q.text(
        80,
        1120,
        "Prototipo académico. No realiza cobro bancario, provisión de red ni mediciones físicas.",
        25,
    )
    q.save()
    q = Diagram("02_red", "Red móvil y alcance del prototipo", 2400, 1100)
    for x, t, ls in [
        (
            70,
            "Terminal del abonado",
            ["Línea y servicio contratado", "Voz, datos y SMS"],
        ),
        (650, "Acceso radio", ["Antena y estación base", "Mediciones de señal"]),
        (
            1230,
            "Transporte y núcleo",
            ["Conectividad del operador", "Fuera de la simulación"],
        ),
        (1810, "Servicios", ["Sesiones y consumo", "Eventos operativos"]),
    ]:
        q.box(x, 220, 500, t, ls, 40)
    for x in [570, 1150, 1730]:
        q.line([(x, 340), (x + 80, 340)])
    q.box(
        500,
        680,
        1400,
        "Plataforma de operaciones",
        [
            "Relaciona inventario, atención y registros técnicos sintéticos.",
            "No implementa protocolos radio ni funciones del núcleo móvil.",
        ],
        44,
    )
    q.text(
        70,
        1000,
        "Esquema didáctico simplificado basado en ETSI TS 138 401 [S3]. No representa una topología real.",
        24,
    )
    q.save()
    # Modelo físico de las nueve tablas, con campos y relaciones resumidas en vías dedicadas.
    q = Diagram("03_ER_negocio", "Modelo físico Oracle de negocio", 2600, 1850)
    layout = {
        "CLIENTE": (60, 150),
        "CONTRATO": (920, 150),
        "PLAN_SERVICIO": (1780, 150),
        "LINEA": (60, 720),
        "PAGO": (920, 720),
        "ESTACION_BASE": (1780, 720),
        "SOLICITUD_ATENCION": (60, 1270),
        "ANTENA": (920, 1270),
        "EQUIPO": (1780, 1270),
    }
    for name, (x, y) in layout.items():
        lines = []
        for definition in D["tables"][name]:
            if definition.startswith(("CHECK", "CONSTRAINT")):
                continue
            parts = definition.split()
            flags = (
                (" PK" if "PRIMARY KEY" in definition else "")
                + (" FK" if "REFERENCES" in definition else "")
                + (" UQ" if "UNIQUE" in definition else "")
            )
            lines.append(parts[0] + " " + parts[1] + flags)

        if name == "CLIENTE":
            lines.append("UQ (tipo_documento, numero_documento)")
        q.box(x, y, 750, name, lines, 23)
    # Canales entre columnas y filas. Cada etiqueta explicita la cardinalidad real.
    for pts, label, pos in [
        ([(810, 250), (920, 250)], "1 a 0..N", (815, 205)),
        ([(1780, 300), (1670, 300)], "1 a 0..N", (1675, 255)),
        (
            [(920, 400), (860, 400), (860, 680), (430, 680), (430, 720)],
            "Contrato 1 a 0..1 línea",
            (470, 637),
        ),
        ([(1290, 492), (1290, 720)], "1 a 0..N", (1320, 610)),
        ([(440, 998), (440, 1270)], "1 a 0..N", (460, 1160)),
        (
            [(2150, 1062), (2150, 1210), (1300, 1210), (1300, 1270)],
            "Estación 1 a 0..N antenas",
            (1490, 1170),
        ),
        ([(2250, 1062), (2250, 1270)], "1 a 0..N", (2280, 1200)),
    ]:
        q.line(pts)
        q.text(*pos, label, 21)
    q.save()
    q = Diagram("04_documentos", "Modelo de documentos MongoDB", 2600, 1750)
    for n, (name, definition) in enumerate(D["collections"].items()):
        schema = definition["validator"].get(
            "$jsonSchema",
            definition["validator"].get("$and", [{}])[0].get("$jsonSchema"),
        )
        ls = []
        for key, spec in schema["properties"].items():
            typ = spec["bsonType"]
            typ = "/".join(typ) if isinstance(typ, list) else typ
            if "properties" in spec:
                typ = "{" + ", ".join(spec["properties"]) + "}"
            if typ == "array":
                typ = "[documentos]" if spec["items"].get("bsonType") == "object" else "[id]"
            ls.append((key + " : " + typ)[:79])
        x = 70 + (n % 3) * 850
        y = 160 + (n // 3) * 770
        q.box(x, y, 790, name, ls, 22)
    q.text(
        70,
        1600,
        "Cada _id identifica un documento. id_linea, id_antena, id_equipo, id_estacion e id_solicitud son referencias externas.",
        23,
    )
    q.save()
    q = Diagram("05_auxiliares", "Modelos auxiliares y seguridad de las referencias", 2400, 1300)
    q.box(
        80,
        180,
        660,
        "UBIGEO_PERU",
        [
            "ubigeo PK",
            "departamento, provincia, distrito",
            "1893 códigos del catálogo INEI",
        ],
        44,
    )
    q.box(
        880,
        180,
        660,
        "ESTACION_UBIGEO",
        ["id_estacion PK y FK", "ubigeo FK", "Una clasificación por estación"],
        44,
    )
    q.box(
        1680,
        180,
        640,
        "ESTACION_BASE",
        [
            "id_estacion PK",
            "Inventario de estaciones",
            "Distrito consistente en la web",
        ],
        44,
    )
    q.line([(740, 290), (880, 290)])
    q.text(750, 235, "1 a N", 23)
    q.line([(1540, 290), (1680, 290)])
    q.text(1548, 235, "0..1 a 1", 22)
    q.box(
        90,
        700,
        1000,
        "AUDITORIA_WEB en Oracle",
        [
            "usuario, fecha y operación",
            "entidad y registro afectado",
            "antes, después y versiones",
            "Sin FK al registro que puede eliminarse",
        ],
        44,
    )
    q.box(
        1320,
        700,
        1000,
        "auditoria_web en MongoDB",
        [
            "Documento y evento en la misma transacción",
            "Datos normalizados antes y después",
            "Operador agrega y consulta el historial",
            "Lector únicamente consulta",
        ],
        44,
    )
    q.save()
    q = Diagram(
        "04_documentos_resumen",
        "Colecciones técnicas y agrupación de la información",
        1500,
        870,
    )
    summary = [
        (
            "consumos_servicio",
            [
                "id_linea y fecha",
                "Servicio, cantidad y unidad",
                "detalle {contexto de consumo}",
            ],
        ),
        (
            "mediciones_senal",
            [
                "id_antena y fecha",
                "metricas {rsrp, rsrq, sinr}",
                "ubicacion {coordenadas}",
            ],
        ),
        (
            "registros_conexion",
            [
                "id_linea y recurso de red",
                "Inicio, fin y resultado",
                "detalle {datos de sesión}",
            ],
        ),
        (
            "eventos_red",
            [
                "Estación y antena afectadas",
                "Severidad y tipo de evento",
                "detalle {contexto del evento}",
            ],
        ),
        (
            "logs_tecnicos",
            [
                "id_equipo y fecha",
                "Nivel, componente y mensaje",
                "contexto {campos técnicos}",
            ],
        ),
        (
            "reportes_incidencia",
            [
                "id_solicitud y diagnóstico",
                "acciones [documentos]",
                "evidencias [documentos]",
            ],
        ),
    ]
    for i, (name, lines) in enumerate(summary):
        q.box(50 + (i % 3) * 480, 150 + (i // 3) * 335, 430, name, lines, 28)
    q.save()
    q = Diagram("06_identidades", "Identidades y operación en TELECOM_AUTH_OWNER", 3000, 2200)
    positions = {
        "AUTH_USERS": (70, 160),
        "AUTH_SESSIONS": (1060, 160),
        "AUTH_ATTEMPTS": (2050, 160),
        "AUTH_EVENTS": (70, 1070),
        "AUTH_RUNS": (1060, 1070),
        "AUTH_JOBS": (2050, 1070),
        "AUTH_MUTEX": (1060, 1640),
    }
    for name, (x, y) in positions.items():
        lines = []
        for row in D["auth_meta"]["columnas"]:
            if row[0] != name:
                continue
            kind = row[2] + (f"({row[8]})" if row[2] == "VARCHAR2" else "")
            lines.append(row[1].lower() + " " + kind)
        q.box(x, y, 880, name, lines, 25)
    q.line([(950, 280), (1060, 280)])
    q.text(962, 220, "1 a N", 23)
    q.text(
        70,
        1990,
        "AUTH_SESSIONS.username referencia a AUTH_USERS.username. El propietario está bloqueado.",
        30,
    )
    q.text(
        70,
        2040,
        "Los campos de verificación se documentan por nombre y tipo; sus valores no se publican.",
        30,
    )
    q.save()
    q = Diagram("07_arquitectura", "Arquitectura de la versión web", 2400, 1400)
    ui = q.box(
        730,
        160,
        940,
        "Interfaz React y TypeScript",
        ["CRUD, consultas integradas y reportes", "Cookies de sesión y formularios"],
        32,
    )
    api = q.box(
        730,
        530,
        940,
        "API FastAPI",
        ["Rutas, servicios y autorización", "Identidad, operación y exportaciones"],
        32,
    )
    q.line([(1200, ui[1] + ui[3]), (1200, 530)])
    for x, title, lines in [
        (50, "Oracle comercial", ["9 tablas de negocio", "Geografía y auditoría"]),
        (
            850,
            "Oracle de identidad",
            ["7 tablas auxiliares", "Usuarios, sesiones y operación"],
        ),
        (
            1650,
            "MongoDB técnico",
            ["6 colecciones de negocio", "Auditoría transaccional"],
        ),
    ]:
        q.box(x, 960, 700, title, lines, 30)
    for x in (400, 1200, 2000):
        q.line([(1200, api[1] + api[3]), (1200, 850), (x, 850), (x, 960)])
    q.text(
        65,
        1280,
        "La aplicación no incorpora una transacción distribuida entre Oracle y MongoDB.",
        25,
    )
    q.save()
    models_pdf()


doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(1.8)
sec.bottom_margin = Cm(1.7)
sec.left_margin = Cm(1.9)
sec.right_margin = Cm(1.9)
sec.different_first_page_header_footer = True
for name in ["Normal", "Body Text"]:
    s = doc.styles[name]
    s.font.name = "Arial"
    s.font.size = Pt(10)
    s.font.color.rgb = RGBColor.from_string("1E293B")
    s.paragraph_format.space_after = Pt(6)
doc.styles["Normal"].paragraph_format.line_spacing = 1.15
for name, size, hex_color, before, after in [
    ("Title", 24, "13354B", 0, 6),
    ("Subtitle", 13, "087F7A", 0, 10),
    ("Heading 1", 16, "13354B", 10, 6),
    ("Heading 2", 12.5, "087F7A", 9, 4),
    ("Heading 3", 10.5, "13354B", 6, 3),
]:
    s = doc.styles[name]
    s.font.name = "Arial"
    s.font.size = Pt(size)
    s.font.bold = name != "Subtitle"
    s.font.color.rgb = RGBColor.from_string(hex_color)
    s.paragraph_format.space_before = Pt(before)
    s.paragraph_format.space_after = Pt(after)
    s.paragraph_format.keep_with_next = True
doc.core_properties.title = "Plataforma de Operaciones de Telecomunicaciones — Informe BD2"
doc.core_properties.author = "Jesús Cordova Cornejo; Fabrizio Castillo Jorge"
update_fields = OxmlElement("w:updateFields")
update_fields.set(qn("w:val"), "true")
doc.settings.element.append(update_fields)
sec.header.paragraphs[
    0
].text = (
    "UNIVERSIDAD RICARDO PALMA   ·   BASE DE DATOS II (2026-2)   ·   TEMA E: TELECOMUNICACIONES"
)
sec.header.paragraphs[0].runs[0].font.size = Pt(8)
sec.header.paragraphs[0].runs[0].font.color.rgb = RGBColor.from_string("516675")
foot = sec.footer.paragraphs[0]
foot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r_foot = foot.add_run("Plataforma de Operaciones de Telecomunicaciones  |  Página ")
r_foot.font.size = Pt(8.5)
r_foot.font.color.rgb = RGBColor.from_string("516675")
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
foot._p.append(fld)


def p(t, style=None, justify=False):
    paragraph = doc.add_paragraph(t, style)
    previous = paragraph._p.getprevious()
    if previous is not None and previous.tag == qn("w:tbl"):
        paragraph.paragraph_format.space_before = Pt(7)
    if justify:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return paragraph


def bullet(text, lead=None):
    para = doc.add_paragraph(style="List Bullet")
    para.paragraph_format.space_after = Pt(3)
    para.paragraph_format.line_spacing = 1.12
    if lead:
        r_lead = para.add_run(lead)
        r_lead.bold = True
        r_lead.font.color.rgb = RGBColor.from_string("13354B")
    para.add_run(text)
    return para


def callout(title, body):
    box = doc.add_table(rows=1, cols=1)
    box.autofit = False
    cell = box.rows[0].cells[0]
    cell.width = Cm(17.2)
    pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F0F7F7")
    pr.append(shd)
    borders = OxmlElement("w:tcBorders")
    for side, sz, color in [
        ("top", "4", "CFE3E2"),
        ("bottom", "4", "CFE3E2"),
        ("right", "4", "CFE3E2"),
        ("left", "24", "087F7A"),
    ]:
        b = OxmlElement("w:" + side)
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), sz)
        b.set(qn("w:color"), color)
        borders.append(b)
    pr.append(borders)
    margins = OxmlElement("w:tcMar")
    for side, val in [("top", "100"), ("bottom", "100"), ("left", "160"), ("right", "140")]:
        m = OxmlElement("w:" + side)
        m.set(qn("w:w"), val)
        m.set(qn("w:type"), "dxa")
        margins.append(m)
    pr.append(margins)
    para = cell.paragraphs[0]
    para.paragraph_format.space_after = Pt(2)
    r_title = para.add_run(title + "\n")
    r_title.bold = True
    r_title.font.size = Pt(9.5)
    r_title.font.color.rgb = RGBColor.from_string("13354B")
    r_body = para.add_run(body)
    r_body.font.size = Pt(9.2)
    r_body.font.color.rgb = RGBColor.from_string("1E293B")
    box.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    return box


def toc():
    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(6)
    run = para.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    placeholder = para.add_run("Tabla de contenido generada automáticamente al exportar en Word.")
    placeholder.italic = True
    placeholder.font.size = Pt(9)
    placeholder.font.color.rgb = RGBColor.from_string("516675")
    run_end = para.add_run()
    run_end._r.append(fld_end)
    return para


def heading(t, level=1):
    return doc.add_heading(t, level)


def page(t):
    doc.add_page_break()
    heading(t)


def table(headers, rows, widths=None, size=8.6):
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = False
    if not widths:
        widths = [17.2 / len(headers)] * len(headers)
    for col, width in zip(t.columns, widths):
        col.width = Cm(width)
    for i, h in enumerate(headers):
        t.rows[0].cells[i].text = h
    repeat = OxmlElement("w:tblHeader")
    t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        for cell, value in zip(t.add_row().cells, row):
            cell.text = str(value)
    borders = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        border = OxmlElement("w:" + edge)
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4")
        border.set(qn("w:color"), "D9D9D9")
        borders.append(border)
    t._tbl.tblPr.append(borders)
    for ri, row in enumerate(t.rows):
        for i, cell in enumerate(row.cells):
            cell.width = Cm(widths[i])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pr = cell._tc.get_or_add_tcPr()
            shd = OxmlElement("w:shd")
            shd.set(
                qn("w:fill"),
                "13354B" if ri == 0 else "F3F6F8" if ri % 2 == 0 else "FFFFFF",
            )
            pr.append(shd)
            margins = OxmlElement("w:tcMar")
            for side, value in [
                ("top", "70"),
                ("bottom", "70"),
                ("left", "100"),
                ("right", "100"),
            ]:
                item = OxmlElement("w:" + side)
                item.set(qn("w:w"), value)
                item.set(qn("w:type"), "dxa")
                margins.append(item)
            pr.append(margins)
            for para in cell.paragraphs:
                para.paragraph_format.space_after = Pt(3)
                para.paragraph_format.space_before = Pt(2)
                if ri > 0 and len(str(cell.text)) < 16:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    run.font.size = Pt(size)
                    run.font.color.rgb = RGBColor.from_string("FFFFFF" if ri == 0 else "000000")
                    run.bold = ri == 0
        pr = row._tr.get_or_add_trPr()
        pr.append(OxmlElement("w:cantSplit"))
    return t


def image(name, caption, width=16.6, max_height=17.5):
    file_path = FIG / (name + ".png")
    with Image.open(file_path) as im:
        iw, ih = im.size
    eff_width = min(width, max_height * (iw / ih))
    pp = p("")
    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pp.paragraph_format.keep_with_next = True
    pp.paragraph_format.space_before = Pt(4)
    pp.paragraph_format.space_after = Pt(2)
    pp.add_run().add_picture(str(file_path), width=Cm(eff_width))
    cp = p(caption)
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(8)
    cp.runs[0].italic = True
    cp.runs[0].font.size = Pt(8.2)
    cp.runs[0].font.color.rgb = RGBColor.from_string("516675")


def shot(rel, caption, width=16.6):
    pp = p("")
    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pp.paragraph_format.keep_with_next = True
    pp.paragraph_format.space_before = Pt(4)
    pp.paragraph_format.space_after = Pt(2)
    pp.add_run().add_picture(str(ROOT / rel), width=Cm(width))
    cp = p(caption)
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(8)
    cp.runs[0].italic = True
    cp.runs[0].font.size = Pt(8.2)
    cp.runs[0].font.color.rgb = RGBColor.from_string("516675")


def code(t, title=None):
    box = doc.add_table(rows=2 if title else 1, cols=1)
    box.autofit = False
    row_idx = 0
    if title:
        hcell = box.rows[0].cells[0]
        hcell.width = Cm(17.2)
        hpr = hcell._tc.get_or_add_tcPr()
        hshd = OxmlElement("w:shd")
        hshd.set(qn("w:fill"), "13354B")
        hpr.append(hshd)
        hm = OxmlElement("w:tcMar")
        for side, val in [("top", "55"), ("bottom", "55"), ("left", "140"), ("right", "120")]:
            m = OxmlElement("w:" + side)
            m.set(qn("w:w"), val)
            m.set(qn("w:type"), "dxa")
            hm.append(m)
        hpr.append(hm)
        hp = hcell.paragraphs[0]
        hp.paragraph_format.space_after = Pt(0)
        hp.paragraph_format.keep_with_next = True
        hr = hp.add_run(title)
        hr.bold = True
        hr.font.name = "Consolas"
        hr.font.size = Pt(8.2)
        hr.font.color.rgb = RGBColor.from_string("FFFFFF")
        box.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        row_idx = 1
    cell = box.rows[row_idx].cells[0]
    cell.width = Cm(17.2)
    pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F6F8FA")
    pr.append(shd)
    borders = OxmlElement("w:tcBorders")
    for side, sz, color in [
        ("top", "4", "D5DEE6"),
        ("bottom", "4", "D5DEE6"),
        ("right", "4", "D5DEE6"),
        ("left", "18", "087F7A"),
    ]:
        b = OxmlElement("w:" + side)
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), sz)
        b.set(qn("w:color"), color)
        borders.append(b)
    pr.append(borders)
    margins = OxmlElement("w:tcMar")
    for side, val in [("top", "85"), ("bottom", "85"), ("left", "140"), ("right", "120")]:
        m = OxmlElement("w:" + side)
        m.set(qn("w:w"), val)
        m.set(qn("w:type"), "dxa")
        margins.append(m)
    pr.append(margins)
    para = cell.paragraphs[0]
    para.paragraph_format.space_after = Pt(0)
    para.paragraph_format.line_spacing = 1.05
    r = para.add_run(t.strip("\n"))
    r.font.name = "Consolas"
    r.font.size = Pt(7.8)
    r.font.color.rgb = RGBColor.from_string("0F172A")
    box.rows[row_idx]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    return box


def report():
    from scripts.entrega.contenido_informe import write

    write(globals())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["modelos", "informe", "todo"], default="todo")
    args = parser.parse_args()
    if args.stage in ("modelos", "todo"):
        diagrams()
    if args.stage in ("informe", "todo"):
        report()
    print("Documentos generados en " + str(OUT))
