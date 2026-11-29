# CSV report function

Upload a CSV file and get back a PDF report with column types, summary statistics, missing
values and charts, produced by a serverless Python function.

**Live demo:** https://csv-report-function.vercel.app

![The demo: running the example and the PDF it returns](docs/demo.gif)

## How it works

```mermaid
flowchart LR
    B[Browser] -->|CSV as request body| V[Vercel function<br>api/report.py]
    C[HTTP event] --> L[AWS Lambda handler]
    V --> L
    L --> R[reader<br>validate]
    R --> A[analysis<br>types and statistics]
    A --> P[report<br>PDF and charts]
    P -->|PDF| L
```

- **One handler, two places.** `lambda_handler.py` takes an AWS Lambda HTTP event. It runs
  in the official Lambda container image (tested locally and in CI), and the Vercel adapter
  turns web requests into the same event. It has **not** been deployed to AWS.
- **Spanish and English spreadsheets.** Delimiter and encoding are detected, and both
  decimal marks (`1,20` and `1.20`) are read.
- **Careful with uploads.** Size, row and column limits; clear error messages with line
  numbers; user text is escaped before it reaches the PDF; the application does not save files.

## Limits

- Files up to 4 MB, 50,000 rows and 50 columns.
- A column is a number or a date only if every present value parses, so one odd value makes
  it text. Values with currency or percent signs stay text.
- Ambiguous dates are read day first.
- Characters outside Windows-1252 appear as "?" in the PDF.
- Free hosting: do not upload personal or confidential data.

See the [plan](docs/PLAN.md) for the phases and what was measured.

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

`examples/sales.csv` is made-up data.

## Run it as an AWS Lambda function, locally

Needs Docker. The script builds the official AWS Lambda Python image with the function,
runs it with the image's built-in emulator and sends requests to it:

```bash
./scripts/test-container.sh
```

The function answers `GET /health` and `POST /report?filename=name.csv` (CSV file as the
raw body; the response is the PDF).

## Run the web page locally

```bash
.venv/bin/python scripts/dev_server.py
```

Then open http://127.0.0.1:8000. The script stands in for Vercel: it serves `public/` and
sends uploads to the function in `api/report.py`.

## License

[MIT](LICENSE)
