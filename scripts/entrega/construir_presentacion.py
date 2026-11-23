"""Generador reproducible de la presentación académica (16 diapositivas) con python-pptx."""

import json
import os
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
SCALE_X = 13.333333 / 1280.0
SCALE_Y = 7.5 / 720.0
NAVY = RGBColor(0x13, 0x35, 0x4B)
TEAL = RGBColor(0x08, 0x7F, 0x7A)
GRAY = RGBColor(0x53, 0x69, 0x75)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CARD_BG = RGBColor(0xF3, 0xF7, 0xF8)
ROW_ALT = RGBColor(0xF1, 0xF5, 0xF6)


def px_x(val):
    return Inches(val * SCALE_X)


def px_y(val):
    return Inches(val * SCALE_Y)


def add_text(slide, value, x, y, w, h, size=24, bold=False, color=NAVY, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(px_x(x), px_y(y), px_x(w), px_y(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for idx, line in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.name = "Arial"
        run.font.size = Pt(size * 0.75)
        run.font.bold = bold
        run.font.color.rgb = color
    return box


def add_node(slide, label, x, y, w=250, h=90, size=22):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px_x(x), px_y(y), px_x(w), px_y(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = TEAL
    shape.line.width = Pt(1.5)
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for idx, line in enumerate(str(label).split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = line
        run.font.name = "Arial"
        run.font.size = Pt(size * 0.75)
        run.font.color.rgb = NAVY
    return shape


def add_arrow(slide, x, y, w=50, h=22, vertical=False):
    kind = MSO_SHAPE.DOWN_ARROW if vertical else MSO_SHAPE.RIGHT_ARROW
    shape = slide.shapes.add_shape(kind, px_x(x), px_y(y), px_x(w), px_y(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = TEAL
    shape.line.fill.background()
    return shape


def add_lines(slide, items, x=75, y=190, w=1100, size=26, gap=84):
    for i, item in enumerate(items):
        add_text(slide, item, x, y + i * gap, w, gap - 12, size=size)


def add_image(slide, base_dir, name, x, y, w, h):
    file = base_dir / name
    if file.is_file():
        slide.shapes.add_picture(str(file), px_x(x), px_y(y), width=px_x(w))
    else:
        add_node(slide, f"Captura referencial:\n{name}", x, y, w, h, size=20)


def add_table(slide, values, cols, y=190, height=405, size=20):
    rows_n, cols_n = len(values), len(values[0])
    shape = slide.shapes.add_table(rows_n, cols_n, px_x(70), px_y(y), px_x(1140), px_y(height))
    tbl = shape.table
    for idx, width in enumerate(cols):
        tbl.columns[idx].width = px_x(width)
    for r, row in enumerate(values):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (ROW_ALT if r % 2 == 0 else WHITE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(val)
            run.font.name = "Arial"
            run.font.size = Pt(size * 0.75)
            run.font.bold = r == 0
            run.font.color.rgb = WHITE if r == 0 else NAVY
    return tbl


def build():
    team = json.loads((ROOT / "scripts/entrega/equipo.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "scripts/entrega/datos_modelo.json").read_text(encoding="utf-8"))
    if data["performance"]["state"] != "VERIFICADO" or not data.get("rehearsal_evidence"):
        raise RuntimeError("Faltan evidencias vigentes en datos_modelo.json.")
    out_dir = Path(
        os.environ.get("TELECOM_DELIVERY_DIR") or (ROOT / f"output/entrega_{team['edition']}")
    ).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    rehearsal_dir = ROOT / data["rehearsal_evidence"]
    cells = [cell for volume in data["performance"]["volumes"] for cell in volume["cells"]]

    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def new_slide(title, notes=""):
        s = prs.slides.add_slide(blank)
        num = len(prs.slides)
        add_text(s, title, 65, 43, 1145, 104, size=50 if num == 1 else 40, bold=True)
        add_text(s, f"{num:02d}", 1190, 674, 50, 25, size=16, color=GRAY, align=PP_ALIGN.RIGHT)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    teacher = team.get("teacher", "Eduardo Yauri Lozano")
    members = team["members"]

    # 01 Portada
    s = new_slide(
        "Plataforma de operaciones\nde telecomunicaciones",
        f"Universidad Ricardo Palma. Base de Datos II 2026-2. Tema e. Docente: {teacher}. "
        f"Integrantes confirmados: {members[0]['name']} {members[0]['code']} y "
        f"{members[1]['name']} {members[1]['code']}. Actualización del {team['updated_local_date']}.",
    )
    add_text(s, "Oracle y MongoDB", 70, 288, 1070, 70, size=44, color=TEAL)
    add_text(s, f"{members[0]['name']}\n{members[0]['code']}", 72, 420, 530, 96, size=28)
    add_text(s, f"{members[1]['name']}\n{members[1]['code']}", 650, 420, 555, 96, size=28)
    add_text(
        s,
        "Universidad Ricardo Palma · Base de Datos II · 2026-2",
        72,
        584,
        1110,
        40,
        size=24,
        color=GRAY,
    )
    add_text(
        s,
        f"Docente: {teacher} · {team['updated_local_date']}",
        72,
        634,
        1110,
        32,
        size=20,
        color=GRAY,
    )

    # 02 Contexto
    s = new_slide(
        "Contexto del servicio móvil en Perú",
        "Fuente: OSIPTEL, 27 de febrero de 2026. Cifras del cierre de 2025, no del prototipo.",
    )
    add_text(s, "Más de 43 millones", 75, 180, 1110, 80, size=56, bold=True, color=TEAL)
    add_text(s, "Líneas habilitadas al cierre de 2025", 80, 265, 1110, 45, size=28)
    add_text(s, "38,2 millones", 75, 350, 1110, 80, size=56, bold=True, color=TEAL)
    add_text(
        s, "Líneas que cursaron tráfico en el último trimestre de 2025", 80, 435, 1110, 60, size=28
    )
    add_text(
        s,
        "El proyecto usa 900 registros de negocio sintéticos",
        80,
        570,
        1110,
        60,
        size=30,
        bold=True,
    )

    # 03 Procesos y alcance
    s = new_slide(
        "Procesos y alcance del proyecto",
        "Mapa de elaboración propia. Relaciona los datos del tema e. Sin provisión real de red.",
    )
    add_node(s, "Contratación", 75, 190, 330, 90, size=26)
    add_arrow(s, 415, 224, 48, 22)
    add_node(s, "Servicio", 475, 190, 330, 90, size=26)
    add_arrow(s, 815, 224, 48, 22)
    add_node(s, "Atención", 875, 190, 330, 90, size=26)
    add_text(
        s, "Cliente y plan\nContrato y línea\nPrecio pactado y pagos", 80, 335, 330, 200, size=26
    )
    add_text(
        s,
        "Estaciones y recursos\nConsumo y conexiones\nSeñal y eventos de red",
        480,
        335,
        330,
        200,
        size=26,
    )
    add_text(
        s, "Solicitud\nDiagnóstico y acciones\nCierre y evidencia", 880, 335, 330, 200, size=26
    )
    add_text(
        s,
        "Sin provisión de red, pagos bancarios ni mediciones físicas",
        80,
        585,
        1110,
        55,
        size=25,
        color=GRAY,
    )

    # 04 Distribución entre motores
    s = new_slide(
        "Distribución entre los motores",
        "Decisiones de diseño contrastadas con el esquema vigente. Referencias lógicas entre motores.",
    )
    add_text(s, "Oracle", 80, 175, 500, 55, size=38, bold=True, color=TEAL)
    add_text(s, "MongoDB", 690, 175, 500, 55, size=38, bold=True, color=TEAL)
    add_text(
        s,
        "Identidad comercial y acuerdos\nClaves y dependencias\nImportes y restricciones\nInventario y solicitudes",
        80,
        275,
        510,
        260,
        size=27,
    )
    add_text(
        s,
        "Registros técnicos por fecha\nMétricas y contextos variables\nAcciones y evidencias anidadas\nValidadores e índices",
        690,
        275,
        510,
        260,
        size=27,
    )
    add_text(s, "Las referencias entre motores son lógicas", 80, 590, 1100, 50, size=29, bold=True)

    # 05 Modelo relacional
    s = new_slide(
        "Modelo relacional de negocio",
        "Fuente: scripts/modelo_telecom.py y metadatos Oracle del corte académico.",
    )
    add_node(s, "Cliente", 70, 180, 220, 75, size=24)
    add_arrow(s, 305, 207, 65, 22)
    add_node(s, "Contrato", 390, 180, 240, 75, size=24)
    add_node(s, "Plan", 750, 180, 220, 75, size=24)
    add_node(s, "Línea", 75, 355, 220, 75, size=24)
    add_node(s, "Pago", 410, 355, 220, 75, size=24)
    add_node(s, "Solicitud", 75, 535, 220, 75, size=24)
    add_node(s, "Estación base", 995, 355, 220, 75, size=24)
    add_node(s, "Antena", 765, 535, 200, 75, size=24)
    add_node(s, "Equipo", 1015, 535, 200, 75, size=24)
    add_text(
        s,
        "9 tablas de negocio\n60 filas en cada una",
        410,
        505,
        350,
        105,
        size=27,
        bold=True,
        color=TEAL,
    )
    add_text(s, "Contrato 1 a 0..1 línea", 700, 288, 490, 42, size=22, color=GRAY)

    # 06 Modelo de documentos
    s = new_slide(
        "Modelo de documentos",
        "Fuente: mongodb/modelo.json y validadores vigentes.",
    )
    doc_cards = [
        ("consumos_servicio\nid_linea y fecha\ndetalle {contexto}", 75, 175),
        ("mediciones_senal\nid_antena y fecha\nmetricas {valores}", 475, 175),
        ("registros_conexion\nid_linea e intervalo\ndetalle {sesión}", 875, 175),
        ("eventos_red\nestación y antena\ndetalle {evento}", 75, 390),
        ("logs_tecnicos\nequipo y fecha\ncontexto {campos}", 475, 390),
        ("reportes_incidencia\nacciones [documentos]\nevidencias [documentos]", 875, 390),
    ]
    for lbl, x, y in doc_cards:
        add_node(s, lbl, x, y, 330, 160, size=22)
    add_text(
        s,
        "6 colecciones de negocio con 60 documentos cada una",
        80,
        605,
        1110,
        48,
        size=27,
        bold=True,
    )

    # 07 Arquitectura e interfaz
    s = new_slide(
        "Arquitectura e interfaz actual",
        f"React y TypeScript con FastAPI, python-oracledb y PyMongo. Captura: {data['rehearsal_evidence']}/02-resumen.png.",
    )
    add_text(
        s,
        "React y TypeScript\nAPI con FastAPI\nOracle y MongoDB\n\nSesión y roles\nCRUD de 15 módulos\nCuentas de base limitadas",
        70,
        195,
        340,
        400,
        size=26,
    )
    add_image(s, rehearsal_dir, "02-resumen.png", 430, 165, 785, 480)

    # 08 Fichas y formularios
    s = new_slide(
        "Fichas y formularios",
        f"Captura del ensayo: {data['rehearsal_evidence']}/04-ficha-cliente-detalle.png.",
    )
    add_text(
        s,
        "Identificación y estado\nContacto agrupado\nReferencias legibles\nErrores junto al campo\nBorrador preservado",
        75,
        220,
        360,
        340,
        size=27,
    )
    add_image(s, rehearsal_dir, "04-ficha-cliente-detalle.png", 460, 165, 750, 480)

    # 09 Seguridad e identidades
    s = new_slide(
        "Seguridad e identidades",
        "Fuente: oracle/10_identidades.sql, web_api/identity.py y SEGURIDAD_DE_ACCESO.md.",
    )
    add_table(
        s,
        [
            ["Capa", "Operador", "Consulta"],
            ["Interfaz y API", "CRUD autorizado", "Lectura; escritura 403"],
            ["Negocio en las bases", "Cambios según objeto", "Solo lectura"],
            ["Auditoría", "Agregar y consultar", "Consultar"],
        ],
        [300, 420, 420],
        y=190,
        height=300,
        size=24,
    )
    add_text(
        s,
        "Sesiones en Oracle, scrypt y revocación persistente",
        80,
        535,
        1120,
        50,
        size=28,
        bold=True,
        color=TEAL,
    )
    add_text(
        s,
        "Credenciales de las bases fuera del navegador y de la entrega",
        80,
        604,
        1110,
        45,
        size=24,
        color=GRAY,
    )

    # 10 Conflictos y auditoría
    s = new_slide(
        "Conflictos y auditoría",
        f"Captura del ensayo: {data['rehearsal_evidence']}/06-conflicto-detalle.png.",
    )
    add_text(
        s,
        "Una versión leída\nDos formularios\nUn guardado\nUn conflicto\n\nHistorial tras la baja",
        70,
        195,
        355,
        400,
        size=27,
    )
    add_image(s, rehearsal_dir, "06-conflicto-detalle.png", 450, 155, 765, 495)

    # 11 Expediente, reportes y consistencia
    s = new_slide(
        "Expediente, reportes y consistencia",
        "Fuentes: web_api/services.py, reports.py, integrity.py y Operations.",
    )
    add_node(s, "Oracle\nCliente, contrato y línea", 75, 190, 330, 120, size=23)
    add_arrow(s, 415, 240, 48, 22)
    add_node(s, "Consulta de expediente\nen la aplicación", 475, 190, 330, 120, size=23)
    add_node(s, "MongoDB\nHistorial técnico", 875, 190, 330, 120, size=23)
    add_lines(
        s,
        [
            "Filtros de periodo y ubicación · exportación CSV y PDF",
            "Revisión periódica de referencias y reparación explícita",
            "Disponibilidad de cinco conexiones y supervisión del servidor",
        ],
        x=80,
        y=395,
        w=1120,
        size=27,
        gap=78,
    )

    # 12 Pruebas funcionales
    s = new_slide(
        "Pruebas funcionales identificadas",
        "Ejecuciones aisladas con verificación criptográfica de cero impacto sobre el origen.",
    )
    add_table(
        s,
        [
            ["Verificación", "Resultado aprobado"],
            ["Regresión con 30 por entidad", "166 pruebas web y 14 de servicio"],
            ["CI sin base de datos", "14 suites Python (106 pruebas) + 6 frontend"],
            ["Ensayo automatizado de navegador", "8 recorridos y 10 auditorías axe-core"],
            ["Recuperación privada", "27 peticiones API y 14 denegaciones"],
            ["Protocolo de recuperación", "15 pruebas y fallo controlado"],
        ],
        [425, 715],
        y=175,
        height=430,
        size=23,
    )
    add_text(
        s,
        "Copias temporales eliminadas y origen conservado",
        80,
        630,
        1110,
        37,
        size=25,
        bold=True,
        color=TEAL,
    )

    # 13 Rendimiento HTTP
    s = new_slide(
        "Rendimiento HTTP medido",
        "Fuente: evidencias/correcciones_rendimiento/resultado.json. Seis escenarios locales.",
    )
    perf_rows = [
        ["Por entidad", "Usuarios", "Peticiones", "p95 acceso ms", "p95 PDF ms", "Errores"]
    ]
    for cell in cells:
        ops = {r["operation"]: r for r in cell["operations"]}
        perf_rows.append(
            [
                str(cell["records_per_entity"]),
                str(cell["users"]),
                str(cell["requests"]),
                f"{ops['acceso']['p95_ms']:.2f}",
                f"{ops['pdf']['p95_ms']:.2f}",
                str(cell["unexpected_errors"]),
            ]
        )
    add_table(s, perf_rows, [170, 145, 220, 215, 215, 175], y=175, height=390, size=20)
    add_text(
        s,
        "99 885 peticiones · 0 errores inesperados",
        80,
        590,
        1110,
        45,
        size=28,
        bold=True,
        color=TEAL,
    )
    add_text(
        s,
        "Cinco minutos por escenario; resultados de este equipo",
        80,
        642,
        1110,
        30,
        size=21,
        color=GRAY,
    )

    # 14 Exportaciones y recuperación
    s = new_slide(
        "Exportaciones y recuperación",
        f"Exportación académica nativa actual: {data['backup_path']}; 12 tablas y 7 colecciones.",
    )
    add_node(s, "Corte estable", 70, 190, 240, 95, size=23)
    add_arrow(s, 320, 227, 40, 20)
    add_node(s, "Dumps nativos", 370, 190, 240, 95, size=23)
    add_arrow(s, 620, 227, 40, 20)
    add_node(s, "Restaurar copia", 670, 190, 240, 95, size=23)
    add_arrow(s, 920, 227, 40, 20)
    add_node(s, "Comparar datos", 970, 190, 240, 95, size=23)
    add_lines(
        s,
        [
            "900 registros de negocio más catálogos y auditoría",
            "Igualdad de contenido, índices, reglas y validadores",
            "Identidades y configuración solo en el respaldo cifrado",
            "Sesiones anteriores invalidadas únicamente en la copia",
        ],
        x=80,
        y=360,
        w=1120,
        size=27,
        gap=70,
    )

    # 15 Pendientes antes de presentar
    s = new_slide(
        "Pendientes antes de presentar",
        "Fuente: evidencias/cierre_h08_h13. H08 y H13 cerrados el 10 de noviembre.",
    )
    add_lines(
        s,
        [
            "Primer ingreso de Fabrizio y cambio de clave inicial",
            "Instalación y recuperación en un segundo equipo (H15)",
            "Copia externa con la clave guardada por separado",
            "Ensayo oral y registro real de seguimiento",
        ],
        x=75,
        y=175,
        w=1130,
        size=27,
        gap=86,
    )

    # 16 Demostración
    s = new_slide(
        "Demostración de 12 a 15 minutos",
        "Guion propuesto, sujeto al tiempo que indique el docente.",
    )
    add_lines(
        s,
        [
            "1  Contexto, motores y modelos",
            "2  Acceso personal, ficha y expediente",
            "3  CRUD en Oracle y MongoDB con datos temporales",
            "4  Consulta sin escritura, conflicto y auditoría",
            "5  Consistencia, reportes y evidencia de recuperación",
        ],
        x=75,
        y=175,
        w=1130,
        size=28,
        gap=86,
    )

    if len(prs.slides) != 16:
        raise RuntimeError("La presentación debe tener exactamente 16 diapositivas.")
    final_path = out_dir / f"Presentacion_Telecom_{team['edition']}_v2.pptx"
    prs.save(str(final_path))
    (out_dir / "presentacion_final.txt").write_text(final_path.name, encoding="utf-8")
    print(
        json.dumps(
            {"status": "OK", "slides": len(prs.slides), "file": str(final_path)}, ensure_ascii=False
        )
    )


if __name__ == "__main__":
    build()
