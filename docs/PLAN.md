# CSV report function: plan

Upload a CSV file, a serverless function processes it, and you get back a PDF report with
summary statistics and charts.

## Goal

Show serverless and cloud skills with something that can be tried in a browser.
Everything must be free and must not require a payment card.

## Hosting decision

- **Handler:** written for AWS Lambda (HTTP event in, response out) and run locally in the
  official AWS Lambda Python container image.
- **Live demo:** Vercel Python function (free plan), calling the same core code.
- **Not claimed:** the project is not deployed to AWS, because opening an AWS or Azure
  account may require a payment card. The README must say so.
- **Open:** Azure for Students needs no card but depends on academic verification. If it
  becomes available, an Azure Functions adapter can be added.

## Architecture

```
browser -> HTTP adapter (Lambda | Vercel) -> core: validate -> analyse -> render PDF
```

The core is plain Python with no cloud imports. Adapters only translate requests and
responses. Files are processed in memory and never stored.

## Phases

0. Skeleton: package, Lambda handler with a health check, tests, CI.
1. Core: read and validate CSV (size and row limits, delimiter and encoding detection,
   clear error messages). Done: 4 MB, 50,000 rows, 50 columns; UTF-8, UTF-16 with BOM or
   Windows-1252; comma, semicolon, tab or pipe.
2. Analysis: column types, summary statistics, missing values. Done. A column is a number
   or a date only if every present value parses; ambiguous dates are read day first; values
   with currency or percent signs stay text.
3. PDF report with charts. Done with ReportLab only (about 23 MB installed with its
   dependencies on macOS arm64, measured 2026-11-29). Characters outside Windows-1252
   show as "?" because the built-in PDF fonts do not cover them.
4. Upload over HTTP in the Lambda handler, tested in the Lambda container image. Done:
   `POST /report?filename=name.csv` with the file as the raw body. Measured on 2026-11-29
   in the local image (arm64): 33 MB of code and libraries; about 0.5 s for a 50,000 row,
   1.2 MB file. The local emulator does not measure memory use.
5. Web page and Vercel deployment. Page (`public/`) and function (`api/report.py`) work with
   the local stand-in server. Deployed on 2026-11-29 to https://csv-report-function.vercel.app;
   checked online: example report, 400 and 413 errors, a 50,000 row file (about 1.7 s).
6. Present: README, diagram, demo GIF, portfolio, LinkedIn. Done on 2026-11-29, except the
   LinkedIn post, which still has to be scheduled.

## To verify before relying on it

- Checked in the Vercel docs and terms on 2026-11-29: request and response bodies 4.5 MB,
  Python 3.12 by default, files under `api/` become functions, the free plan is for personal
  or non-commercial use only.
- Memory use for the largest accepted file, and bundle size inside the Vercel runtime.
