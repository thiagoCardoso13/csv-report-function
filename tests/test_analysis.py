from datetime import datetime

import pytest

from csv_report.analysis import analyse
from csv_report.reader import read_csv


def _column(*cells: str, delimiter: str = ";"):
    data = delimiter.join(["value", "id"]) + "\n"
    data += "".join(f'"{cell}"{delimiter}{i}\n' for i, cell in enumerate(cells))
    return analyse(read_csv(data.encode()))[0]


def test_number_summary():
    column = _column("1", "2", "3", "10")

    assert (column.kind, column.count, column.missing) == ("number", 4, 0)
    assert column.summary.minimum == 1
    assert column.summary.maximum == 10
    assert column.summary.mean == 4
    assert column.summary.median == 2.5
    assert column.summary.stdev == pytest.approx(4.0825, abs=1e-4)


@pytest.mark.parametrize(
    ("cells", "delimiter", "values"),
    [
        (("1,20", "0,95"), ";", [1.2, 0.95]),
        (("1.234,5", "2"), ";", [1234.5, 2]),
        (("1,234.5", "2"), ",", [1234.5, 2]),
        (("1.5", "-2"), ";", [1.5, -2]),
        # Ambiguous on their own: the delimiter decides.
        (("1,234",), ";", [1.234]),
        (("1,234",), ",", [1234]),
        (("1.234",), ";", [1234]),
        (("1.234",), ",", [1.234]),
    ],
)
def test_reads_both_decimal_marks(cells, delimiter, values):
    assert _column(*cells, delimiter=delimiter).summary.values == values


@pytest.mark.parametrize("cell", ["03201", "1234567890123456", "12€", "50%", "1,2,3", "inf"])
def test_codes_and_symbols_stay_text(cell):
    assert _column(cell).kind == "text"


def test_zero_and_decimals_below_one_are_numbers():
    assert _column("0", "0,5").kind == "number"


def test_day_first_dates():
    column = _column("05/01/2026", "31/01/2026")

    assert column.kind == "date"
    assert column.summary.first == datetime(2026, 1, 5)
    assert column.summary.last == datetime(2026, 1, 31)


def test_month_first_when_a_value_requires_it():
    assert _column("01/31/2026").summary.first == datetime(2026, 1, 31)


def test_iso_dates_with_time():
    assert _column("2026-01-31 10:30").summary.first == datetime(2026, 1, 31, 10, 30)


def test_impossible_date_is_text():
    assert _column("31/02/2026").kind == "text"


def test_missing_values_do_not_change_the_type():
    column = _column("1", "", "N/A", "null", "-", "3")

    assert (column.kind, column.count, column.missing) == ("number", 2, 4)


def test_empty_column_and_single_value():
    assert _column("", "NA").kind == "empty"
    assert _column("7").summary.stdev is None


def test_text_summary():
    column = _column("Elche", "Alicante", "Elche")

    assert column.summary.unique == 2
    assert column.summary.top == [("Elche", 2), ("Alicante", 1)]
