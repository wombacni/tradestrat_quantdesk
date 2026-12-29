# ruff: noqa: E501
"""The loader against a made-up server: the key goes to the interface alone, a damaged file is not kept."""
import io
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer

import full_load as fl
import pytest


@pytest.fixture
def server():
    seen = []
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("stocks.csv", "ticker,date\nA,2000-01-03\n")
    good = b.getvalue()

    class H(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            seen.append((self.path, self.headers.get("x-api-key")))
            if self.path.startswith("/data/"):
                table = self.path[6:].split("?")[0]
                code = 401 if self.headers.get("x-api-key") != "right" else 403 if table == "funds" else 302
                self.send_response(code)
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/file/{table}")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(good if self.path.endswith("stocks") else good[:-30])

        def log_message(self, *a):
            pass
    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/data/", seen
    s.shutdown()


def test_loads_once_and_keeps_the_key_from_the_file_host(server, tmp_path, capsys):
    api, seen = server
    row = fl.fetch("stocks", "right", tmp_path, api)
    assert row["inside"] == [("stocks.csv", 25)] and (tmp_path / "stocks.zip").exists()
    assert seen == [("/data/stocks?years=full", "right"), ("/file/stocks", None)]
    assert fl.fetch("stocks", "right", tmp_path, api) == {} and len(seen) == 2
    assert "right" not in capsys.readouterr().out


@pytest.mark.parametrize("table, key, word", [("stocks", "wrong", "not accepted"), ("funds", "right", "plan"),
                                              ("actions", "right", "damaged")])
def test_says_what_is_wrong_and_keeps_nothing(server, tmp_path, table, key, word):
    with pytest.raises(SystemExit, match=word):
        fl.fetch(table, key, tmp_path, server[0])
    assert not list(tmp_path.iterdir())
