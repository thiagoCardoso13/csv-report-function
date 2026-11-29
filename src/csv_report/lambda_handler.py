"""AWS Lambda adapter for HTTP events (function URL / API Gateway payload 2.0).

POST /report?filename=sales.csv with the CSV file as the raw body returns the PDF.
"""

import base64
import binascii
import json
import re

from csv_report.reader import MAX_BYTES, CsvError
from csv_report.report import build_report

MAX_FILENAME = 100


def handler(event: dict, context: object) -> dict:
    method = event.get("requestContext", {}).get("http", {}).get("method")
    path = event.get("rawPath")
    if method == "GET" and path == "/health":
        return _json(200, {"status": "ok"})
    if method == "POST" and path == "/report":
        return _report(event)
    return _json(404, {"error": "not found"})


def _report(event: dict) -> dict:
    body = event.get("body") or ""
    try:
        if event.get("isBase64Encoded"):
            data = base64.b64decode(body, validate=True)
        else:
            data = body.encode()
    except binascii.Error:
        return _json(400, {"error": "The request body is not valid base64."})
    if len(data) > MAX_BYTES:
        return _json(
            413, {"error": f"The file is too large: the limit is {MAX_BYTES // 1_000_000} MB."}
        )
    filename = (event.get("queryStringParameters") or {}).get("filename") or "data.csv"
    filename = filename[-MAX_FILENAME:]
    try:
        pdf = build_report(data, filename)
    except CsvError as error:
        return _json(400, {"error": str(error)})
    return {
        "statusCode": 200,
        "headers": {
            "content-type": "application/pdf",
            "content-disposition": f'attachment; filename="{_download_name(filename)}"',
        },
        "body": base64.b64encode(pdf).decode(),
        "isBase64Encoded": True,
    }


def _download_name(filename: str) -> str:
    """A header-safe PDF name: the uploaded name must not be able to add header content."""
    stem = filename.rsplit(".", 1)[0]
    return (re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-") or "report") + ".pdf"


def _json(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }
