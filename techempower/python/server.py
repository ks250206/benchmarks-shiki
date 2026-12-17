#!/usr/bin/env python3
"""TechEmpower Web Framework Benchmarks (lightweight subset): the Python reference for techempower/server.shiki.

  - GET /plaintext : "Hello, World!" (text/plain)
  - GET /json      : {"message":"Hello, World!"} (application/json)
  - GET /db        : Single SQLite query returning a random World row as JSON
  - GET /fortunes  : Fetch all Fortune rows, append an extra fortune, sort by
                     message, render an HTML-escaped table

http.server.ThreadingHTTPServer (HTTP/1.1 keep-alive, one thread per
connection) with one sqlite3 connection per thread. Every response carries
"Server: Python"; anything else is a 404.

Usage: server.py [--db PATH] [--port N]   (defaults: techempower.sqlite3, 8080)
Standard library only; runs on CPython 3.9+ and PyPy 3.9.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sqlite3
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HELLO = "Hello, World!"
EXTRA_FORTUNE = "Additional fortune added at request time."
FORTUNES_HEAD = (
    "<!DOCTYPE html><html><head><title>Fortunes</title></head><body><table>"
    "<tr><th>id</th><th>message</th></tr>"
)
FORTUNES_TAIL = "</table></body></html>"

# The same characters as Shiki's std.html.escape (html.escape would write &#x27; for ').
HTML_ESCAPES = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})

_local = threading.local()


def to_json(obj: dict) -> bytes:
    return json.dumps(obj, separators=(",", ":")).encode()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    # Buffer each response into a single write; handle_one_request flushes it.
    wbufsize = 1 << 16
    disable_nagle_algorithm = True

    def version_string(self) -> str:
        return "Python"

    def log_message(self, format: str, *args) -> None:  # no access log
        pass

    def db(self) -> sqlite3.Connection:
        conn = getattr(_local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.server.db_path)
            _local.conn = conn
        return conn

    def respond(self, status: int, content_type: str | None = None, body: bytes = b"") -> None:
        self.send_response(status)
        if content_type is not None:
            self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_db(self) -> None:
        row = self.db().execute(
            "SELECT id, randomnumber FROM world WHERE id = ?", (random.randint(1, 10000),)
        ).fetchone()
        if row is None:
            self.respond(404)
            return
        self.respond(200, "application/json", to_json({"id": row[0], "randomnumber": row[1]}))

    def handle_fortunes(self) -> None:
        rows = self.db().execute("SELECT id, message FROM fortune").fetchall()
        rows.append((0, EXTRA_FORTUNE))
        rows.sort(key=lambda r: r[1])
        trs = "".join(
            "<tr><td>" + str(fid) + "</td><td>" + message.translate(HTML_ESCAPES) + "</td></tr>"
            for fid, message in rows
        )
        body = FORTUNES_HEAD + trs + FORTUNES_TAIL
        self.respond(200, "text/html; charset=utf-8", body.encode())

    def do_GET(self) -> None:
        path = self.path
        try:
            if path == "/plaintext":
                self.respond(200, "text/plain; charset=utf-8", HELLO.encode())
            elif path == "/json":
                self.respond(200, "application/json", to_json({"message": HELLO}))
            elif path == "/db":
                self.handle_db()
            elif path == "/fortunes":
                self.handle_fortunes()
            else:
                self.respond(404)
        except sqlite3.Error as e:
            print(f"{path}: {e}", file=sys.stderr)
            self.respond(500)

    def not_found(self) -> None:
        self.respond(404)

    do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = not_found


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 1024

    def __init__(self, address: tuple, db_path: str) -> None:
        self.db_path = db_path
        super().__init__(address, Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", default="techempower.sqlite3", help="SQLite database seeded by seed.py")
    parser.add_argument("--port", type=int, default=8080, help="TCP port on 127.0.0.1")
    args = parser.parse_args()

    # sqlite3.connect would create a missing file; fail early instead.
    if not os.path.isfile(args.db):
        print(f"database not found: {args.db}", file=sys.stderr)
        sys.exit(1)
    try:
        check = sqlite3.connect(args.db)
        check.execute("SELECT id, randomnumber FROM world LIMIT 1").fetchall()
        check.execute("SELECT id, message FROM fortune LIMIT 1").fetchall()
        check.close()
    except sqlite3.Error as e:
        print(f"{args.db}: {e}", file=sys.stderr)
        sys.exit(1)

    addr = ("127.0.0.1", args.port)
    try:
        httpd = Server(addr, args.db)
    except OSError as e:
        print(f"{addr[0]}:{addr[1]}: {e}", file=sys.stderr)
        sys.exit(1)
    with httpd:
        print(f"Python TechEmpower server listening on http://{addr[0]}:{addr[1]}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
