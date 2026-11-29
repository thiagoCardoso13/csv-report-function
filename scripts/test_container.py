"""Send HTTP-style events to the function running in the AWS Lambda container image.

The image includes an emulator that takes the event as the body of an invocation request.
Run through scripts/test-container.sh. Standard library only.
"""

import base64
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:9000/2015-03-31/functions/function/invocations"


def invoke(method: str, path: str, data: bytes = b"") -> tuple[dict, float]:
    event = {
        "rawPath": path,
        "requestContext": {"http": {"method": method}},
        "queryStringParameters": {"filename": "upload.csv"},
        "body": base64.b64encode(data).decode(),
        "isBase64Encoded": True,
    }
    started = time.monotonic()
    request = urllib.request.Request(URL, data=json.dumps(event).encode())
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response), time.monotonic() - started


def wait_until_ready() -> None:
    for _ in range(60):
        try:
            invoke("GET", "/health")
            return
        except (urllib.error.URLError, ConnectionError):
            time.sleep(0.5)
    sys.exit("the container did not answer")


def main() -> None:
    wait_until_ready()
    example = (Path(__file__).parent.parent / "examples" / "sales.csv").read_bytes()
    largest = "a,b,c\n" + "".join(f"2026-01-01,{i},x{i}\n" for i in range(50_000))
    for name, data in [("example", example), ("50,000 rows", largest.encode())]:
        response, seconds = invoke("POST", "/report", data)
        assert response["statusCode"] == 200, response
        pdf = base64.b64decode(response["body"])
        assert pdf.startswith(b"%PDF"), pdf[:20]
        print(f"{name}: {len(data):,} bytes in, {len(pdf):,} bytes out, {seconds:.2f} s")
    response, _ = invoke("POST", "/report", b"a,b\n")
    assert response["statusCode"] == 400, response
    print("bad file: 400", json.loads(response["body"])["error"])


if __name__ == "__main__":
    main()
