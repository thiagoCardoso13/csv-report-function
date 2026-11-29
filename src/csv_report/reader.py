"""Read and validate an uploaded CSV file. Standard library only."""

import codecs
import csv
import io
from dataclasses import dataclass
from itertools import islice

# Vercel Functions reject request bodies over 4.5 MB, so stay below that.
MAX_BYTES = 4_000_000
MAX_ROWS = 50_000
MAX_COLUMNS = 50
DELIMITERS = (",", ";", "\t", "|")
SAMPLE_ROWS = 100


class CsvError(ValueError):
    """A problem with the uploaded file. The message is meant for the person uploading."""


@dataclass(frozen=True)
class Table:
    columns: list[str]
    rows: list[list[str]]
    encoding: str
    delimiter: str


def read_csv(data: bytes) -> Table:
    if len(data) > MAX_BYTES:
        raise CsvError(f"The file is too large: the limit is {MAX_BYTES // 1_000_000} MB.")
    text, encoding = _decode(data)
    if not text.strip():
        raise CsvError("The file is empty.")
    delimiter = _detect_delimiter(text)
    columns, rows = _parse(text, delimiter)
    return Table(columns, rows, encoding, delimiter)


def _decode(data: bytes) -> tuple[str, str]:
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encodings = ["utf-16"]
    elif b"\x00" in data:
        raise CsvError("This does not look like a text file. Export it as CSV and try again.")
    else:
        # cp1252 is what Excel commonly writes on Western European Windows.
        encodings = ["utf-8-sig", "cp1252"]
    for encoding in encodings:
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise CsvError("The text encoding is not supported. Save the file as UTF-8.")


def _reader(text: str, delimiter: str):
    return csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)


def _detect_delimiter(text: str) -> str:
    """Pick the delimiter that splits the header and gives the most consistent rows."""
    best, best_score = ",", (0.0, 1)
    for delimiter in DELIMITERS:
        try:
            sample = [row for row in islice(_reader(text, delimiter), SAMPLE_ROWS) if row]
        except csv.Error:
            continue
        if not sample or len(sample[0]) < 2:
            continue
        width = len(sample[0])
        score = (sum(len(row) == width for row in sample) / len(sample), width)
        if score > best_score:
            best, best_score = delimiter, score
    return best


def _parse(text: str, delimiter: str) -> tuple[list[str], list[list[str]]]:
    reader = _reader(text, delimiter)
    columns: list[str] = []
    rows: list[list[str]] = []
    try:
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            if not columns:
                if len(row) > MAX_COLUMNS:
                    raise CsvError(f"Too many columns: the limit is {MAX_COLUMNS}.")
                columns = _column_names(row)
                continue
            if len(row) != len(columns):
                raise CsvError(
                    f"Line {reader.line_num} has {len(row)} values, "
                    f"but the header has {len(columns)}."
                )
            if len(rows) == MAX_ROWS:
                raise CsvError(f"Too many rows: the limit is {MAX_ROWS:,}.")
            rows.append([cell.strip() for cell in row])
    except csv.Error as error:
        raise CsvError(f"Line {reader.line_num} is not valid CSV: {error}.") from error
    if not rows:
        raise CsvError("The file has a header but no data rows.")
    return columns, rows


def _column_names(header: list[str]) -> list[str]:
    """Name empty headers and number repeated ones, so every column is distinct."""
    names: list[str] = []
    for position, cell in enumerate(header, start=1):
        base = cell.strip() or f"column_{position}"
        name, copy = base, 2
        while name in names:
            name, copy = f"{base}_{copy}", copy + 1
        names.append(name)
    return names
