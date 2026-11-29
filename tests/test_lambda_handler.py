import json

from csv_report.lambda_handler import handler


def _event(method: str, path: str) -> dict:
    return {"rawPath": path, "requestContext": {"http": {"method": method}}}


def test_health():
    response = handler(_event("GET", "/health"), None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"status": "ok"}


def test_unknown_route():
    assert handler(_event("GET", "/nope"), None)["statusCode"] == 404
