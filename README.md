# CSV report function

Upload a CSV file and get back a PDF report with summary statistics and charts, produced by
a serverless function.

**Status:** the PDF report works from the command line and through the Lambda handler
(tested locally, not deployed to AWS). The web page and the function run on Vercel.

**Live demo:** https://csv-report-function.vercel.app See the [plan](docs/PLAN.md).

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

## Run it as an AWS Lambda function, locally

Needs Docker. The script builds the official AWS Lambda Python image with the function,
runs it with the image's built-in emulator and sends requests to it:

```bash
./scripts/test-container.sh
```

The function answers `GET /health` and `POST /report?filename=name.csv` (CSV file as the
raw body; the response is the PDF). It has not been deployed to AWS.

## Run the web page locally

```bash
.venv/bin/python scripts/dev_server.py
```

Then open http://127.0.0.1:8000. The script stands in for Vercel: it serves `public/` and
sends uploads to the function in `api/report.py`.
