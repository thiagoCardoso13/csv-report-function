import io
from datetime import datetime
from pathlib import Path

import pytest
from pypdf import PdfReader

from csv_report import __main__ as cli
from csv_report import charts
from csv_report.analysis import analyse
from csv_report.reader import CsvError, read_csv
from csv_report.report import build_report

EXAMPLE = Path(__file__).parent.parent / "examples" / "sales.csv"


def _text(pdf: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages)


def _bars(*cells: str):
    return charts.bars_for(analyse(read_csv(("v\n" + "\n".join(cells)).encode()))[0])


def test_example_report():
    text = _text(build_report(EXAMPLE.read_bytes(), "sales.csv"))

    for expected in ["Report: sales.csv", "300 rows, 6 columns", "unit_price (number)", "Median"]:
        assert expected in text


def test_user_text_is_not_read_as_markup():
    data = b'<img src="/etc/passwd"/>,b\n<b>x</b>,1\n<b>x</b>,2\n'

    text = _text(build_report(data, "<i>name</i>.csv"))

    assert "<i>name</i>.csv" in text
    assert "<img" in text
    assert "<b>x</b>" in text


def test_unsupported_characters_become_question_marks():
    text = _text(build_report("город,n\nx,1\n".encode(), "a.csv"))

    assert "?????" in text


def test_wide_file_with_long_names_and_empty_column():
    header = ",".join(f"{'column' * 20}{i}" for i in range(50))
    row = ",".join([""] + ["1"] * 49)

    pdf = build_report(f"{header}\n{row}\n".encode(), "wide.csv")

    assert "No values in this column." in _text(pdf)


def test_bad_file_raises():
    with pytest.raises(CsvError):
        build_report(b"", "a.csv")


@pytest.mark.parametrize(
    ("value", "text"),
    [(1234.0, "1,234"), (4.5, "4.50"), (0.8, "0.80"), (0.123, "0.123"), (0.00005, "5e-05")],
)
def test_number_format(value, text):
    assert charts.format_number(value) == text


def test_few_numbers_get_one_bar_each():
    assert _bars("1", "2", "2") == [("1", 1), ("2", 2)]


def test_many_numbers_are_binned_without_losing_rows():
    bars = _bars(*map(str, range(100)))

    assert len(bars) == 8
    assert sum(count for _, count in bars) == 100


def test_months_without_rows_are_kept():
    assert _bars("2026-01-05", "2026-04-05") == [
        ("2026-01", 1),
        ("2026-02", 0),
        ("2026-03", 0),
        ("2026-04", 1),
    ]


def test_long_date_ranges_stay_short():
    values = [datetime(1900, 1, 1).date(), datetime(2026, 1, 1).date()]

    bars = charts._date_bars(values)

    assert len(bars) <= charts.MAX_PERIODS
    assert sum(count for _, count in bars) == 2


def test_all_different_text_has_no_chart():
    assert _bars("a", "b", "c") == []


def test_command_line(tmp_path, capsys):
    target = tmp_path / "out.pdf"

    assert cli.main([str(EXAMPLE), str(target)]) == 0
    assert target.read_bytes().startswith(b"%PDF")
    assert cli.main([str(tmp_path / "missing.csv"), str(target)]) == 1
    assert cli.main([]) == 2
