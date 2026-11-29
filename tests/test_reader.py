import pytest

from csv_report import reader
from csv_report.reader import CsvError, read_csv


@pytest.mark.parametrize("delimiter", [",", ";", "\t", "|"])
def test_detects_delimiter(delimiter):
    data = f"city{delimiter}visitors\nElche{delimiter}10\n".encode()

    table = read_csv(data)

    assert table.delimiter == delimiter
    assert table.columns == ["city", "visitors"]
    assert table.rows == [["Elche", "10"]]


def test_semicolon_file_with_decimal_commas():
    table = read_csv(b"product;price\nbread;1,20\nmilk;0,95\n")

    assert table.delimiter == ";"
    assert table.rows[0] == ["bread", "1,20"]


def test_single_column_with_commas_in_quotes():
    table = read_csv(b'name\n"Smith, John"\n')

    assert table.columns == ["name"]
    assert table.rows == [["Smith, John"]]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252", "utf-16"])
def test_reads_common_encodings(encoding):
    table = read_csv("año,país\n2026,España\n".encode(encoding))

    assert table.columns == ["año", "país"]
    assert table.rows == [["2026", "España"]]


def test_quoted_line_break_and_blank_lines():
    table = read_csv(b'\na,b\n\n"two\nlines",1\n,\n')

    assert table.rows == [["two\nlines", "1"]]


def test_names_empty_and_repeated_headers():
    table = read_csv(b"x,,x,x_2\n1,2,3,4\n")

    assert table.columns == ["x", "column_2", "x_2", "x_2_2"]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"", "empty"),
        (b"  \n \n", "empty"),
        (b"a,b\n", "no data rows"),
        (b"a,b\n1,2\n3,4,5\n", "Line 3 has 3 values"),
        (b"a,b\n1,2\n3\n", "Line 3 has 1 values"),
        (b'a,b\n1,"unterminated\n', "not valid CSV"),
        (b"PK\x03\x04\x00\x00", "text file"),
        (b"a\n\x81\n", "encoding"),
    ],
)
def test_rejects_bad_files(data, message):
    with pytest.raises(CsvError, match=message):
        read_csv(data)


@pytest.mark.parametrize(
    ("limit", "value", "message"),
    [
        ("MAX_BYTES", 5, "too large"),
        ("MAX_ROWS", 1, "Too many rows"),
        ("MAX_COLUMNS", 1, "Too many columns"),
    ],
)
def test_enforces_limits(monkeypatch, limit, value, message):
    monkeypatch.setattr(reader, limit, value)

    with pytest.raises(CsvError, match=message):
        read_csv(b"a,b\n1,2\n3,4\n")
