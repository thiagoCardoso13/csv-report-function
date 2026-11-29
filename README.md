# CSV report function

Upload a CSV file and get back a PDF report with summary statistics and charts, produced by
a serverless function.

**Status:** CSV reading, validation and column analysis done; no report yet. See the [plan](docs/PLAN.md).

## Run the tests

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/pytest -q
```
