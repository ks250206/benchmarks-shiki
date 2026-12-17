#!/usr/bin/env python3
"""Verify and benchmark TechEmpower endpoints on http://127.0.0.1:8080."""

import concurrent.futures
import http.client
import json
import shutil
import subprocess
import sys
import time

HOST = "127.0.0.1"
PORT = 8080
ENDPOINTS = ["/plaintext", "/json", "/db", "/fortunes"]


def fetch(path: str) -> tuple[int, dict[str, str], str]:
    conn = http.client.HTTPConnection(HOST, PORT, timeout=5)
    conn.request("GET", path)
    resp = conn.getresponse()
    body = resp.read().decode("utf-8")
    headers = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return resp.status, headers, body


def verify() -> None:
    st, _, body = fetch("/plaintext")
    assert st == 200 and body == "Hello, World!", f"/plaintext failed: {st} {body!r}"

    st, _, body = fetch("/json")
    assert st == 200 and json.loads(body) == {"message": "Hello, World!"}, f"/json failed: {st} {body!r}"

    st, _, body = fetch("/db")
    obj = json.loads(body)
    assert st == 200 and 1 <= obj["id"] <= 10000 and 1 <= obj["randomnumber"] <= 10000, f"/db failed: {obj}"

    st, _, body = fetch("/fortunes")
    assert st == 200 and "&lt;script&gt;" in body and "Additional fortune added at request time." in body, f"/fortunes failed"
    print("All 4 TechEmpower endpoints verified OK.")


def bench_python(path: str, total: int = 500, concurrency: int = 8) -> float:
    def worker(n: int) -> None:
        conn = http.client.HTTPConnection(HOST, PORT, timeout=5)
        for _ in range(n):
            conn.request("GET", path)
            resp = conn.getresponse()
            resp.read()
        conn.close()

    per_worker = total // concurrency
    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futs = [ex.submit(worker, per_worker) for _ in range(concurrency)]
        for f in futs:
            f.result()
    dt = time.perf_counter() - t0
    return (per_worker * concurrency) / dt


def main() -> None:
    verify()
    wrk = shutil.which("wrk")
    oha = shutil.which("oha")
    for path in ENDPOINTS:
        url = f"http://{HOST}:{PORT}{path}"
        if wrk:
            print(f"\n=== wrk {path} ===")
            subprocess.run([wrk, "-t4", "-c32", "-d5s", url], check=False)
        elif oha:
            print(f"\n=== oha {path} ===")
            subprocess.run([oha, "-c", "32", "-z", "5s", url], check=False)
        else:
            rps = bench_python(path)
            print(f"{path:12s}: {rps:8.1f} req/s (Python fallback client)")


if __name__ == "__main__":
    main()
