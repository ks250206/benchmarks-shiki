#!/usr/bin/env python3
"""Verify and benchmark the TechEmpower endpoints of a running server.

Works against any of the servers in this directory (Shiki `server.shiki`,
Go `go/server`, Python `python/server.py`); they all listen on
http://127.0.0.1:8080 by default.

    python3 bench.py                      # verify, then load-test with the best client found
    python3 bench.py --client wrk -d 10   # force wrk, 10 s per endpoint
    python3 bench.py --verify-only        # correctness check only

Load-test clients, best first: `wrk`, `oha`, then a built-in Python client.
The Python client is itself the bottleneck (it tops out at a few thousand
requests per second on a typical machine), so its numbers measure the
client, not the server. Install `wrk` (e.g. `apt-get install wrk`) or `oha`
for meaningful results.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import http.client
import json
import re
import shutil
import subprocess
import sys
import time

ENDPOINTS = ["/plaintext", "/json", "/db", "/fortunes"]

# Kept as module-level defaults so `import bench; bench.verify()` still works.
HOST = "127.0.0.1"
PORT = 8080

RPS_RE = re.compile(r"Requests/sec:\s+([0-9.]+)")


def fetch(path: str, host: str = HOST, port: int = PORT) -> tuple[int, dict[str, str], str]:
    conn = http.client.HTTPConnection(host, port, timeout=5)
    conn.request("GET", path)
    resp = conn.getresponse()
    body = resp.read().decode("utf-8")
    headers = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return resp.status, headers, body


def verify(host: str = HOST, port: int = PORT) -> None:
    st, _, body = fetch("/plaintext", host, port)
    assert st == 200 and body == "Hello, World!", f"/plaintext failed: {st} {body!r}"

    st, _, body = fetch("/json", host, port)
    assert st == 200 and json.loads(body) == {"message": "Hello, World!"}, f"/json failed: {st} {body!r}"

    st, _, body = fetch("/db", host, port)
    obj = json.loads(body)
    assert st == 200 and 1 <= obj["id"] <= 10000 and 1 <= obj["randomnumber"] <= 10000, f"/db failed: {obj}"

    st, _, body = fetch("/fortunes", host, port)
    assert st == 200 and "&lt;script&gt;" in body and "Additional fortune added at request time." in body, "/fortunes failed"

    st, _, _ = fetch("/missing", host, port)
    assert st == 404, f"/missing should be 404, got {st}"
    print("All 4 TechEmpower endpoints verified OK.")


def bench_python(path: str, host: str, port: int, duration: float, concurrency: int) -> float:
    deadline = time.perf_counter() + duration

    def worker() -> int:
        conn = http.client.HTTPConnection(host, port, timeout=5)
        done = 0
        while time.perf_counter() < deadline:
            conn.request("GET", path)
            conn.getresponse().read()
            done += 1
        conn.close()
        return done

    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        total = sum(f.result() for f in [ex.submit(worker) for _ in range(concurrency)])
    return total / (time.perf_counter() - t0)


def run_tool(cmd: list[str]) -> float | None:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    print(proc.stdout, end="")
    m = RPS_RE.search(proc.stdout)
    return float(m.group(1)) if m else None


def pick_client(choice: str) -> tuple[str, str | None]:
    if choice == "python":
        return "python", None
    if choice in ("wrk", "oha"):
        path = shutil.which(choice)
        if not path:
            sys.exit(f"--client {choice}: `{choice}` is not on PATH")
        return choice, path
    for name in ("wrk", "oha"):
        path = shutil.which(name)
        if path:
            return name, path
    return "python", None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default=HOST)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--client", choices=["auto", "wrk", "oha", "python"], default="auto")
    ap.add_argument("-d", "--duration", type=float, default=5.0, help="seconds per endpoint (default 5)")
    ap.add_argument("-c", "--connections", type=int, default=32, help="concurrent connections (default 32)")
    ap.add_argument("-t", "--threads", type=int, default=4, help="wrk threads (default 4)")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()

    verify(args.host, args.port)
    if args.verify_only:
        return

    client, tool = pick_client(args.client)
    if client == "python":
        sys.stderr.write(
            "WARNING: using the built-in Python client. It saturates at a few thousand req/s, so the\n"
            "         figures below measure the client rather than the server. Install `wrk` or `oha`.\n"
        )
    # The Python client uses at most 8 threads; it cannot drive more connections usefully.
    connections = min(args.connections, 8) if client == "python" else args.connections
    results: list[tuple[str, float | None]] = []
    for path in ENDPOINTS:
        url = f"http://{args.host}:{args.port}{path}"
        print(f"\n=== {client} {path} ===")
        if client == "wrk":
            threads = max(1, min(args.threads, args.connections))
            rps = run_tool([tool, f"-t{threads}", f"-c{args.connections}", f"-d{args.duration:g}s", url])
        elif client == "oha":
            rps = run_tool([tool, "--no-tui", "-c", str(args.connections), "-z", f"{args.duration:g}s", url])
        else:
            rps = bench_python(path, args.host, args.port, args.duration, connections)
            print(f"{rps:.1f} req/s")
        results.append((path, rps))

    print(f"\nSummary ({client}, {connections} connections, {args.duration:g} s per endpoint)")
    for path, rps in results:
        shown = f"{rps:,.0f} req/s" if rps is not None else "n/a"
        print(f"  {path:12s} {shown:>16s}")


if __name__ == "__main__":
    main()
