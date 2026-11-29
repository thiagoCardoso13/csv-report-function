"""Column types, summary statistics and missing values. Standard library only."""

import re
import statistics
from collections import Counter
from dataclasses import dataclass
from datetime import datetime

from csv_report.reader import Table

MISSING = {"", "-", "na", "n/a", "nan", "null", "none"}
TOP_VALUES = 5
# Longer integer parts are almost always identifiers, and floats would lose digits.
MAX_INTEGER_DIGITS = 15


def _number_pattern(thousands: str, decimal: str) -> re.Pattern[str]:
    t, d = re.escape(thousands), re.escape(decimal)
    return re.compile(rf"[+-]?(?:\d{{1,3}}(?:{t}\d{{3}})+|\d+)(?:{d}\d+)?")


# decimal mark -> (thousands separator, pattern)
NUMBER_STYLES = {
    ".": (",", _number_pattern(",", ".")),
    ",": (".", _number_pattern(".", ",")),
}
DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%d/%m/%Y",  # tried before the US order, so ambiguous dates are read day first
    "%m/%d/%Y",
    "%d-%m-%Y",
)


@dataclass(frozen=True)
class NumberSummary:
    minimum: float
    maximum: float
    mean: float
    median: float
    stdev: float | None
    values: list[float]


@dataclass(frozen=True)
class DateSummary:
    first: datetime
    last: datetime
    values: list[datetime]


@dataclass(frozen=True)
class TextSummary:
    unique: int
    top: list[tuple[str, int]]


@dataclass(frozen=True)
class Column:
    name: str
    kind: str  # "number", "date", "text" or "empty"
    count: int
    missing: int
    summary: NumberSummary | DateSummary | TextSummary | None


def analyse(table: Table) -> list[Column]:
    # Files separated by semicolons usually come from locales that use a decimal comma.
    preferred = "," if table.delimiter == ";" else "."
    return [
        _analyse_column(name, [row[index] for row in table.rows], preferred)
        for index, name in enumerate(table.columns)
    ]


def _analyse_column(name: str, cells: list[str], preferred: str) -> Column:
    present = [cell for cell in cells if cell.lower() not in MISSING]
    missing = len(cells) - len(present)
    if not present:
        return Column(name, "empty", 0, missing, None)
    if (numbers := _parse_numbers(present, preferred)) is not None:
        kind, summary = "number", _summarise_numbers(numbers)
    elif (dates := _parse_dates(present)) is not None:
        kind, summary = "date", DateSummary(min(dates), max(dates), dates)
    else:
        counts = Counter(present)
        kind, summary = "text", TextSummary(len(counts), counts.most_common(TOP_VALUES))
    return Column(name, kind, len(present), missing, summary)


def _parse_numbers(cells: list[str], preferred: str) -> list[float] | None:
    """Parse the whole column with one decimal mark, or return None."""
    for decimal in sorted(NUMBER_STYLES, key=lambda mark: mark != preferred):
        thousands, pattern = NUMBER_STYLES[decimal]
        if not all(pattern.fullmatch(cell) for cell in cells):
            continue
        plain = [cell.replace(thousands, "").replace(decimal, ".") for cell in cells]
        if any(_looks_like_code(value) for value in plain):
            return None
        return [float(value) for value in plain]
    return None


def _looks_like_code(value: str) -> bool:
    """Postal codes ("03201") and long identifiers must stay text."""
    integer = value.lstrip("+-").split(".")[0]
    return len(integer) > MAX_INTEGER_DIGITS or (len(integer) > 1 and integer.startswith("0"))


def _parse_dates(cells: list[str]) -> list[datetime] | None:
    for date_format in DATE_FORMATS:
        try:
            return [datetime.strptime(cell, date_format) for cell in cells]
        except ValueError:
            continue
    return None


def _summarise_numbers(values: list[float]) -> NumberSummary:
    return NumberSummary(
        minimum=min(values),
        maximum=max(values),
        mean=statistics.fmean(values),
        median=statistics.median(values),
        stdev=statistics.stdev(values) if len(values) > 1 else None,
        values=values,
    )
