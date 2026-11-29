"""Local use: python -m csv_report input.csv output.pdf"""

import sys
from pathlib import Path

from csv_report.reader import CsvError
from csv_report.report import build_report


def main(arguments: list[str]) -> int:
    if len(arguments) != 2:
        print("usage: python -m csv_report input.csv output.pdf", file=sys.stderr)
        return 2
    source, target = map(Path, arguments)
    try:
        target.write_bytes(build_report(source.read_bytes(), source.name))
    except (CsvError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
