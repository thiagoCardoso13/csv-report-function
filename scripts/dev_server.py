"""Local stand-in for Vercel: serves public/ and sends POST /api/report to the function."""

import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

from report import handler as ReportHandler  # noqa: E402


class DevHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path.split("?")[0] != "/api/report":
            self.send_error(404)
            return
        ReportHandler.do_POST(self)

    _send = ReportHandler._send


def make_server(port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(
        ("127.0.0.1", port), partial(DevHandler, directory=str(ROOT / "public"))
    )


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"http://127.0.0.1:{port}")
    make_server(port).serve_forever()
