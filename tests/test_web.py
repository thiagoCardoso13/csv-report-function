import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from dev_server import make_server  # noqa: E402


@pytest.fixture(scope="module")
def url():
    server = make_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_upload_returns_pdf(url):
    data = (ROOT / "examples" / "sales.csv").read_bytes()

    with urllib.request.urlopen(f"{url}/api/report?filename=my%20sales.csv", data=data) as r:
        assert r.headers["content-type"] == "application/pdf"
        assert r.headers["content-disposition"] == 'attachment; filename="my-sales.pdf"'
        assert r.read().startswith(b"%PDF")


def test_bad_file_returns_the_message(url):
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(f"{url}/api/report", data=b"a,b\n")

    assert error.value.code == 400
    assert "no data rows" in json.load(error.value)["error"]


def test_page_example_matches_the_repository_example():
    assert (ROOT / "public" / "sales.csv").read_bytes() == (
        ROOT / "examples" / "sales.csv"
    ).read_bytes()
