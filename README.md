# CSV report function

Upload a CSV file and get back a PDF report with summary statistics and charts, produced by
a serverless function.

**Status:** the PDF report works from the command line; no web upload yet. See the [plan](docs/PLAN.md).

## Run the tests

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/pytest -q
```

## Try it locally

```bash
PYTHONPATH=src .venv/bin/python -m csv_report examples/sales.csv report.pdf
```

`examples/sales.csv` is made-up data. Characters outside Windows-1252 appear as "?" in the
report.
