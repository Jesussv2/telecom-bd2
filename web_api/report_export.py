"""Exportaciones con los mismos filtros del reporte y texto tratado como datos."""

from app.runtime import font_files
import csv
import io
import threading
from datetime import datetime, timezone
from decimal import Decimal
from html import escape
from app.metadata import LIMA


def value_text(value, key=""):
    if value is None:
        return ""
    if isinstance(value, datetime):
        aware = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
        return aware.astimezone(LIMA).strftime("%d/%m/%Y %H:%M")
    if key == "monto":
        return f"{Decimal(str(value)):.2f}"
    return str(value)


def csv_bytes(report):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow([column["label"] for column in report["columns"]])
    for row in report["rows"]:
        values = []
        for column in report["columns"]:
            text = value_text(row.get(column["key"]), column["key"])
            if isinstance(row.get(column["key"]), str) and text.lstrip().startswith(
                ("=", "+", "-", "@", "\t", "\r", "\n")
            ):
                text = "'" + text
            values.append(text)
        writer.writerow(values)
    return ("\ufeff" + stream.getvalue()).encode("utf-8")


_font_lock = threading.Lock()


def pdf_bytes(report):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle

    with _font_lock:
        if "Telecom" not in pdfmetrics.getRegisteredFontNames():
            font, bold = font_files()
            pdfmetrics.registerFont(TTFont("Telecom", str(font)))
            pdfmetrics.registerFont(TTFont("TelecomBold", str(bold)))
    navy = colors.HexColor("#0d263b")
    teal = colors.HexColor("#107c76")
    muted = colors.HexColor("#6a7f90")
    output = io.BytesIO()
    page = landscape(A4)
    width = page[0] - 72
    doc = SimpleDocTemplate(
        output,
        pagesize=page,
        leftMargin=36,
        rightMargin=36,
        topMargin=58,
        bottomMargin=42,
        title=report["title"],
        author="Telecom Académica Perú",
    )
    text = ParagraphStyle("Text", fontName="Telecom", fontSize=8.5, leading=12, textColor=navy)
    title = ParagraphStyle(
        "Title", parent=text, fontName="TelecomBold", fontSize=19, leading=24, spaceAfter=10
    )
    small = ParagraphStyle("Small", parent=text, fontSize=8, leading=11, textColor=muted)
    head = ParagraphStyle(
        "Head", parent=text, fontName="TelecomBold", fontSize=8, textColor=colors.white
    )

    def p(value, style=text):
        return Paragraph(escape(str(value)), style)

    def readable(key, value):
        result = value_text(value, key)
        if (
            key in {"medio", "estado", "tipo", "severidad", "prioridad", "categoria", "servicio"}
            and result != "SMS"
        ):
            result = result.replace("_", " ").lower().capitalize()
        return result

    generated = value_text(datetime.fromisoformat(report["generated_at"]))
    story = [
        p(report["title"], title),
        p(report["description"], small),
        p(f"Generado: {generated} (Lima) | {report['total']} filas", small),
        Spacer(1, 14),
    ]
    metrics = []
    for item in report["summary"]:
        value = item["value"]
        unit = item.get("unit", "")
        formatted = (
            f"S/ {Decimal(str(value)):,.2f}"
            if unit == "PEN"
            else str(value) + (" " + unit if unit else "")
        )
        metrics.append(p(item["label"] + " : " + formatted))
    summary = LongTable([metrics], colWidths=[width / max(1, len(metrics))] * len(metrics))
    summary.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#edf6f3")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#d6e7e2")),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    story.extend([summary, Spacer(1, 18)])
    weights = {
        "cliente": 1.7,
        "descripcion": 2.2,
        "fecha": 1.15,
        "estacion": 1.35,
        "departamento": 1.0,
        "distrito": 1.15,
        "contrato": 1.2,
        "operacion": 1.25,
    }
    widths = [weights.get(c["key"], 0.85) for c in report["columns"]]
    total = sum(widths)
    widths = [width * w / total for w in widths]
    cells = [[p(c["label"], head) for c in report["columns"]]]
    cells.extend(
        [
            [p(readable(c["key"], row.get(c["key"]))) for c in report["columns"]]
            for row in report["rows"]
        ]
    )
    if not report["rows"]:
        story.append(p("No se encontraron registros con los filtros seleccionados."))
    else:
        table = LongTable(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), navy),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#f5f8fa")],
                    ),
                    ("LINEBELOW", (0, 0), (-1, 0), 1, teal),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#e2e9ee")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(table)

    def decorate(canvas, document):
        canvas.saveState()
        canvas.setFillColor(navy)
        canvas.setFont("TelecomBold", 12)
        canvas.drawString(36, page[1] - 30, "telecom.")
        canvas.setFont("Telecom", 8)
        canvas.setFillColor(muted)
        canvas.drawRightString(page[0] - 36, page[1] - 30, "Operaciones en Perú")
        canvas.setStrokeColor(colors.HexColor("#e0e7ed"))
        canvas.line(36, 31, page[0] - 36, 31)
        canvas.setFont("Telecom", 7)
        canvas.drawString(
            36, 20, "Proyecto académico | Oracle + MongoDB | Importes en PEN y horas de Lima"
        )
        canvas.drawRightString(page[0] - 36, 20, f"Página {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    return output.getvalue()
