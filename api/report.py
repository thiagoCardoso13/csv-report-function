"""Vercel adapter: POST /api/report?filename=sales.csv with the CSV file as the body.

Translates the request into the same event the AWS Lambda handler takes.
"""

import base64
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from csv_report.lambda_handler import handler as lambda_handler  # noqa: E402
from csv_report.reader import MAX_BYTES  # noqa: E402


class handler(BaseHTTPRequestHandler):  # noqa: N801 - Vercel looks for this name
    def do_POST(self):
        try:
            length = int(self.headers.get("content-length", 0))
        except ValueError:
            length = -1
        if length < 0:
            self._send(
                400,
                {"content-type": "application/json"},
                json.dumps({"error": "Invalid Content-Length."}).encode(),
            )
            return
        # Never read more than one byte past the limit; the shared handler then rejects it.
        data = self.rfile.read(min(length, MAX_BYTES + 1))
        query = parse_qs(urlsplit(self.path).query)
        response = lambda_handler(
            {
                "rawPath": "/report",
                "requestContext": {"http": {"method": "POST"}},
                "queryStringParameters": {key: values[0] for key, values in query.items()},
                "body": base64.b64encode(data).decode(),
                "isBase64Encoded": True,
            },
            None,
        )
        body = response["body"]
        if response.get("isBase64Encoded"):
            body = base64.b64decode(body)
        else:
            body = body.encode()
        self._send(response["statusCode"], response["headers"], body)

    def _send(self, status: int, headers: dict, body: bytes) -> None:
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
