import base64
import json

import pytest

from csv_report import lambda_handler
from csv_report.lambda_handler import handler

CSV = "city,visitors\nElche,10\nAlicante,20\n"


def _event(method: str, path: str, body: str | None = None, **extra) -> dict:
    return {"rawPath": path, "requestContext": {"http": {"method": method}}, "body": body, **extra}


def _error(response: dict) -> str:
    return json.loads(response["body"])["error"]


def test_health():
    response = handler(_event("GET", "/health"), None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"status": "ok"}


@pytest.mark.parametrize(("method", "path"), [("GET", "/nope"), ("GET", "/report")])
def test_unknown_route(method, path):
    assert handler(_event(method, path), None)["statusCode"] == 404


@pytest.mark.parametrize("encoded", [False, True])
def test_upload_returns_pdf(encoded):
    body = base64.b64encode(CSV.encode()).decode() if encoded else CSV
    event = _event(
        "POST",
        "/report",
        body,
        isBase64Encoded=encoded,
        queryStringParameters={"filename": "visits.csv"},
    )

    response = handler(event, None)

    assert response["statusCode"] == 200
    assert response["headers"]["content-type"] == "application/pdf"
    assert response["headers"]["content-disposition"] == 'attachment; filename="visits.pdf"'
    assert base64.b64decode(response["body"]).startswith(b"%PDF")


def test_filename_cannot_inject_headers():
    event = _event(
        "POST", "/report", CSV, queryStringParameters={"filename": 'a"\r\nSet-Cookie: x.csv'}
    )

    header = handler(event, None)["headers"]["content-disposition"]

    assert header == 'attachment; filename="a-Set-Cookie-x.pdf"'


@pytest.mark.parametrize(
    ("body", "encoded", "message"),
    [
        (None, False, "empty"),
        ("a,b\n", False, "no data rows"),
        ("not base64!", True, "base64"),
    ],
)
def test_bad_requests(body, encoded, message):
    response = handler(_event("POST", "/report", body, isBase64Encoded=encoded), None)

    assert response["statusCode"] == 400
    assert message in _error(response)


def test_too_large(monkeypatch):
    monkeypatch.setattr(lambda_handler, "MAX_BYTES", 5)

    assert handler(_event("POST", "/report", CSV), None)["statusCode"] == 413
