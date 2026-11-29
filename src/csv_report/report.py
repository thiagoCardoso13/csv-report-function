"""Render the analysis of a table as a PDF."""

import io
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table

from csv_report import charts
from csv_report.analysis import Column, analyse
from csv_report.reader import read_csv

MARGIN = 48
WIDTH = A4[0] - 2 * MARGIN
TABLE_STYLE = [
    ("FONT", (0, 0), (-1, -1), charts.FONT, charts.FONT_SIZE),
    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", charts.FONT_SIZE),
    ("TEXTCOLOR", (0, 0), (-1, -1), charts.INK),
    ("LINEBELOW", (0, 0), (-1, 0), 0.7, charts.AXIS),
    ("LEFTPADDING", (0, 0), (-1, -1), 3),
]
DELIMITER_NAMES = {",": "comma", ";": "semicolon", "\t": "tab", "|": "pipe"}


def build_report(data: bytes, filename: str) -> bytes:
    """CSV bytes in, PDF bytes out. Raises CsvError for files that cannot be read."""
    table = read_csv(data)
    columns = analyse(table)
    styles = getSampleStyleSheet()
    story = [
        _paragraph(f"Report: {filename}", styles["Title"]),
        _paragraph(
            f"{len(table.rows):,} rows, {len(columns)} columns. Read as {table.encoding}, "
            f"{DELIMITER_NAMES[table.delimiter]} separated.",
            styles["Normal"],
        ),
        Spacer(1, 12),
        _overview(columns),
    ]
    for column in columns:
        story.append(_section(column, styles))

    output = io.BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        title=f"Report: {_printable(filename)}",
    )
    document.build(story, onFirstPage=_page_number, onLaterPages=_page_number)
    return output.getvalue()


def _printable(text: str) -> str:
    """The built-in PDF fonts only cover Windows-1252; show other characters as "?"."""
    return text.encode("cp1252", "replace").decode("cp1252")


def _paragraph(text: str, style) -> Paragraph:
    # Paragraph reads markup (including image tags), so user text must always be escaped.
    return Paragraph(escape(_printable(text)), style)


def _cell(text: str, width: float) -> str:
    return charts.fit(_printable(text), width - 8)


def _overview(columns: list[Column]) -> Table:
    widths = [WIDTH - 210, 70, 70, 70]
    rows = [["Column", "Type", "Values", "Missing"]]
    rows += [[_cell(c.name, widths[0]), c.kind, f"{c.count:,}", f"{c.missing:,}"] for c in columns]
    return Table(rows, colWidths=widths, style=TABLE_STYLE, repeatRows=1, hAlign="LEFT")


def _section(column: Column, styles) -> KeepTogether:
    parts = [Spacer(1, 10), _paragraph(f"{column.name} ({column.kind})", styles["Heading2"])]
    summary = column.summary
    if column.kind == "number":
        names = ["Minimum", "Maximum", "Mean", "Median", "Std. deviation"]
        stats = [summary.minimum, summary.maximum, summary.mean, summary.median, summary.stdev]
        values = ["n/a" if value is None else charts.format_number(value) for value in stats]
        parts.append(
            Table([names, values], colWidths=[WIDTH / 5] * 5, style=TABLE_STYLE, hAlign="LEFT")
        )
        caption = "Rows by value"
    elif column.kind == "date":
        parts.append(
            _paragraph(
                f"From {summary.first:%Y-%m-%d} to {summary.last:%Y-%m-%d}.", styles["Normal"]
            )
        )
        caption = "Rows by period"
    elif column.kind == "text":
        noun = "value" if summary.unique == 1 else "values"
        parts.append(_paragraph(f"{summary.unique:,} distinct {noun}.", styles["Normal"]))
        caption = "Most frequent values"
    else:
        parts.append(_paragraph("No values in this column.", styles["Normal"]))
        caption = ""

    bars = [(_printable(label), count) for label, count in charts.bars_for(column)]
    if bars:
        parts += [
            Spacer(1, 6),
            _paragraph(caption, styles["Italic"]),
            Spacer(1, 4),
            charts.bar_chart(bars, WIDTH),
        ]
    return KeepTogether(parts)


def _page_number(canvas, document) -> None:
    canvas.setFont(charts.FONT, charts.FONT_SIZE)
    canvas.setFillColor(charts.MUTED)
    canvas.drawRightString(A4[0] - MARGIN, MARGIN / 2, f"Page {document.page}")
