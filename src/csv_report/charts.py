"""Turn a column into (label, count) pairs and draw them as horizontal bars."""

from collections import Counter
from datetime import date, timedelta

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth

from csv_report.analysis import Column

# One series per chart, so one hue and no legend: the heading names the column.
BAR = HexColor("#2a78d6")
INK = HexColor("#0b0b0b")
MUTED = HexColor("#52514e")
AXIS = HexColor("#c3c2b7")
FONT, FONT_SIZE = "Helvetica", 8
ROW_HEIGHT, BAR_HEIGHT = 15, 10
LABEL_WIDTH, VALUE_WIDTH = 150, 40
MAX_BINS = 12
MAX_PERIODS = 24

Bars = list[tuple[str, int]]


def format_number(value: float) -> str:
    if value == int(value):
        return f"{int(value):,}"
    if abs(value) >= 1:
        return f"{value:,.2f}"
    text = f"{value:.4g}"
    # Keep at least two decimals, so 0.8 lines up with 4.50.
    return f"{value:.2f}" if len(text.partition(".")[2]) == 1 else text


def bars_for(column: Column) -> Bars:
    if column.kind == "number":
        return _number_bars(column.summary.values)
    if column.kind == "date":
        return _date_bars([value.date() for value in column.summary.values])
    if column.kind == "text":
        # A column where every value is different (names, IDs) has nothing to compare.
        top = column.summary.top
        return list(top) if top[0][1] > 1 else []
    return []


def _number_bars(values: list[float]) -> Bars:
    distinct = sorted(set(values))
    if len(distinct) <= MAX_BINS:
        counts = Counter(values)
        return [(format_number(value), counts[value]) for value in distinct]
    # Sturges' rule for the number of equal-width bins.
    bins = min(MAX_BINS, len(values).bit_length() + 1)
    low, width = distinct[0], (distinct[-1] - distinct[0]) / bins
    counts = Counter(min(int((value - low) / width), bins - 1) for value in values)
    return [
        (
            f"{format_number(low + i * width)} to {format_number(low + (i + 1) * width)}",
            counts[i],
        )
        for i in range(bins)
    ]


def _date_bars(values: list[date]) -> Bars:
    """Count by day, month or year, keeping the empty periods in between."""
    first, last = min(values), max(values)
    span = (last - first).days
    if span <= MAX_PERIODS:
        counts = Counter(values)
        days = [first + timedelta(days=i) for i in range(span + 1)]
        return [(day.isoformat(), counts[day]) for day in days]
    months = (last.year - first.year) * 12 + last.month - first.month + 1
    if months <= MAX_PERIODS:
        counts = Counter((v.year, v.month) for v in values)
        keys = [divmod(first.year * 12 + first.month - 1 + i, 12) for i in range(months)]
        return [(f"{year}-{month + 1:02}", counts[year, month + 1]) for year, month in keys]
    years = last.year - first.year + 1
    step = -(-years // MAX_PERIODS)
    counts = Counter((v.year - first.year) // step for v in values)
    return [
        (_year_label(first.year + i * step, step, last.year), counts[i])
        for i in range(-(-years // step))
    ]


def _year_label(start: int, step: int, last: int) -> str:
    end = min(start + step - 1, last)
    return str(start) if end == start else f"{start} to {end}"


def fit(text: str, width: float, font: str = FONT, size: float = FONT_SIZE) -> str:
    """Shorten text with an ellipsis until it fits the width."""
    text = " ".join(text.split())
    if stringWidth(text, font, size) <= width:
        return text
    while text and stringWidth(text + "…", font, size) > width:
        text = text[:-1]
    return text + "…"


def bar_chart(bars: Bars, width: float) -> Drawing:
    height = len(bars) * ROW_HEIGHT
    drawing = Drawing(width, height)
    longest = max(count for _, count in bars)
    scale = (width - LABEL_WIDTH - VALUE_WIDTH) / longest
    for index, (label, count) in enumerate(bars):
        y = height - (index + 1) * ROW_HEIGHT + (ROW_HEIGHT - BAR_HEIGHT) / 2
        drawing.add(_text(LABEL_WIDTH - 6, y + 2, fit(label, LABEL_WIDTH - 6), MUTED, "end"))
        length = count * scale
        if count:
            _add_bar(drawing, LABEL_WIDTH, y, max(length, 1))
        drawing.add(_text(LABEL_WIDTH + length + 4, y + 2, f"{count:,}", INK, "start"))
    drawing.add(Line(LABEL_WIDTH, 0, LABEL_WIDTH, height, strokeColor=AXIS, strokeWidth=0.7))
    return drawing


def _add_bar(drawing: Drawing, x: float, y: float, length: float) -> None:
    """A bar with a rounded data end and a square end on the baseline."""
    radius = min(3, length / 2)
    drawing.add(
        Rect(x, y, length, BAR_HEIGHT, rx=radius, ry=radius, fillColor=BAR, strokeColor=None)
    )
    drawing.add(Rect(x, y, length - radius, BAR_HEIGHT, fillColor=BAR, strokeColor=None))


def _text(x: float, y: float, text: str, color, anchor: str) -> String:
    return String(x, y, text, fontName=FONT, fontSize=FONT_SIZE, fillColor=color, textAnchor=anchor)
