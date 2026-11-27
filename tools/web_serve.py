#!/usr/bin/env python3
"""A local preview of the randomizer's web page (round R3, lane W1; docs/design/m16-web-page.md 6).

    python3 tools/web_serve.py [--port 8000] [--dir web]       (make web-serve [WEB_PORT=8000])

Python's http.server on 127.0.0.1 only, serving web/ (its links art/ and LICENSE.txt followed). One extra address,
/dev/schema.json, is the settings schema made live from tools/rando/schema.py, for the stub builder
(index.html?worker=stub, web/dev/stub-worker.js). Browsers allow the page's Web Crypto and workers on localhost, not
on a file:// address. Nothing is sent anywhere; stop it with Ctrl+C.
"""
import argparse
import functools
import importlib
import http.server
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.rando import schema as SC  # noqa: E402


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{
        ".wasm": "application/wasm", ".mjs": "text/javascript", ".js": "text/javascript", ".webp": "image/webp",
        ".json": "application/json", ".gba": "application/octet-stream"})

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path.split("?")[0] == "/dev/schema.json":
            body = importlib.reload(SC).schema_json().encode()      # edits to schema.py show without a restart
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--port", type=int, default=int(os.environ.get("WEB_PORT") or 8000))
    ap.add_argument("--dir", default=os.path.join(ROOT, "web"))
    a = ap.parse_args(argv)
    handler = functools.partial(Handler, directory=a.dir)
    with http.server.ThreadingHTTPServer(("127.0.0.1", a.port), handler) as httpd:
        print("serving %s at http://localhost:%d/ (the stub builder: http://localhost:%d/?worker=stub); Ctrl+C stops"
              % (os.path.relpath(a.dir, ROOT), a.port, a.port), flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
