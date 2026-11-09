"""Tabla paginada con texto agrupado por página y párrafos solo cuando se necesitan."""

from reportlab.lib import colors
from reportlab.platypus import Flowable, Paragraph, LongTable, TableStyle


class ReportTable(Flowable):
    def __init__(self, cells, widths, heights=None, offset=0):
        super().__init__()
        self.cells, self.widths, self.offset = cells, widths, offset
        self.width = sum(widths)
        self.heights = (
            heights
            if heights is not None
            else [
                max(
                    [12]
                    + [
                        value.wrap(width - 14, 100000)[1]
                        for value, width in zip(row, widths)
                        if isinstance(value, Paragraph)
                    ]
                )
                + 16
                for row in cells
            ]
        )
        self.height = sum(self.heights)

    def wrap(self, *args):
        return self.width, self.height

    def split(self, width, height):
        used = self.heights[0]
        count = 1
        while count < len(self.cells) and used + self.heights[count] <= height:
            used += self.heights[count]
            count += 1
        if count == 1:
            if height > 400 and len(self.cells) > 1 and self.heights[1] > height - self.heights[0]:
                table = LongTable(self.cells, colWidths=self.widths, repeatRows=1, splitInRow=1)
                table.setStyle(
                    TableStyle(
                        [
                            ("FONTNAME", (0, 0), (-1, -1), "Telecom"),
                            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d263b")),
                        ]
                    )
                )
                return table.split(width, height)
            return []
        if count == len(self.cells):
            return [self]
        return [
            ReportTable(self.cells[:count], self.widths, self.heights[:count], self.offset),
            ReportTable(
                [self.cells[0]] + self.cells[count:],
                self.widths,
                [self.heights[0]] + self.heights[count:],
                self.offset + count - 1,
            ),
        ]

    def draw(self):
        canvas = self.canv
        y = self.height
        for index, (row, height) in enumerate(zip(self.cells, self.heights)):
            bottom = y - height
            canvas.setFillColor(
                colors.HexColor("#0d263b")
                if index == 0
                else colors.white
                if (index + self.offset) % 2
                else colors.HexColor("#f5f8fa")
            )
            canvas.rect(0, bottom, self.width, height, stroke=0, fill=1)
            canvas.setStrokeColor(
                colors.HexColor("#107c76") if index == 0 else colors.HexColor("#e2e9ee")
            )
            canvas.setLineWidth(1 if index == 0 else 0.3)
            canvas.line(0, bottom, self.width, bottom)
            x = 0

            def new_text():
                text = canvas.beginText()
                text.setFont("Telecom", 8.5)
                text.setFillColor(colors.HexColor("#0d263b"))
                return text

            text = new_text()
            pending = False
            for value, width in zip(row, self.widths):
                if isinstance(value, Paragraph):
                    if pending:
                        canvas.drawText(text)
                        text = new_text()
                        pending = False
                    _, h = value.wrap(width - 14, height - 16)
                    value.drawOn(canvas, x + 7, y - 8 - h)
                else:
                    text.setTextOrigin(x + 7, y - 16.5)
                    text.textOut(value)
                    pending = True
                x += width
            y = bottom
            if pending:
                canvas.drawText(text)
