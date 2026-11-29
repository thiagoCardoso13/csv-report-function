"""AWS Lambda adapter for HTTP events (function URL / API Gateway payload 2.0)."""

import json


def handler(event: dict, context: object) -> dict:
    request = event.get("requestContext", {}).get("http", {})
    if request.get("method") == "GET" and event.get("rawPath") == "/health":
        return _json(200, {"status": "ok"})
    return _json(404, {"error": "not found"})


def _json(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }
