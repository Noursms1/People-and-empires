"""Serve the slice locally: one page, /state, /tick. Standard library only.

No build step and no dependency: the page is static and the numbers come from the
engine through preview/slice.py. Run it with

    python3 preview/slice_server.py --port 4174

and open http://127.0.0.1:4174/ .
"""
import argparse
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import slice as slice_mod  # noqa: E402

PAGE = os.path.join(HERE, "slice.html")


class Handler(BaseHTTPRequestHandler):
    world = None
    coefficients = None
    record = None
    lock = None

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(PAGE, encoding="utf-8") as handle:
                self._send(200, handle.read(), "text/html; charset=utf-8")
        elif self.path == "/state":
            with self.lock:
                body = slice_mod.payload(self.world, self.coefficients, self.record)
            self._send(200, json.dumps(body, ensure_ascii=False))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path == "/tick":
            with self.lock:
                before, after = slice_mod.advance(self.world, self.coefficients, self.record)
            self._send(200, json.dumps({"before": before, "after": after}, ensure_ascii=False))
        elif self.path == "/path":
            # a fresh world every time, so the path is always month 0 to month 12, and nothing is stored
            with self.lock:
                body = slice_mod.path(self.record, self.coefficients)
            self._send(200, json.dumps(body, ensure_ascii=False))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def log_message(self, fmt, *args):
        pass


def make_server(port=0, record=None):
    record = record if record is not None else slice_mod.load_record()
    coefficients = slice_mod.coefficients()
    world = slice_mod.build(record, coefficients)
    handler = type("BoundHandler", (Handler,), {
        "world": world, "coefficients": coefficients, "record": record,
        "lock": threading.Lock(),
    })
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def main():
    parser = argparse.ArgumentParser(description="the playable slice, local only")
    parser.add_argument("--port", type=int, default=4174)
    args = parser.parse_args()
    httpd = make_server(args.port)
    print("slice: http://127.0.0.1:%d/  (dummy world, local only)" % httpd.server_address[1])
    httpd.serve_forever()


if __name__ == "__main__":
    main()
