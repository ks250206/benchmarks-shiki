#!/usr/bin/env python3
"""Scaling & empirical time-complexity benchmark driver for benchmarks-shiki.

Measures internal kernel elapsed times across multiple input sizes N for:
  - 1brc/onebrc
  - db-benchmark/db_benchmark (total + per-stage breakdown)
  - clbg/pidigits
  - clbg/reverse_complement
  - clbg/k_nucleotide
  - clbg/fasta

Fits log-log power laws T(N) ~ c * N^alpha (with R^2) to classify O(N),
O(N log N), O(N^2), etc. across Shiki Interp, Shiki Native, Shiki WASI p1,
Go, CPython, and PyPy.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIKI = os.environ.get("SHIKI", "shiki")
PYTHON = os.environ.get("PYTHON", "python3")
PYPY = os.environ.get("PYPY", "pypy3")
WASMTIME = shutil.which("wasmtime")
WASMTIME_FLAGS = ["-W", "gc=y,function-references=y,exceptions=y,max-wasm-stack=8388608"]
WORK = ROOT / "target" / "scaling_work"

RE_1BRC = re.compile(r"1BRC:\s+\d+\s+rows in\s+([0-9.]+)\s+s")
RE_ELAPSED_EQ = re.compile(r"elapsed=([0-9.]+)\s+s")
RE_ELAPSED_COL = re.compile(r"elapsed:\s+([0-9.]+)\s+s")
RE_DB_MS = re.compile(r"^(data generation|Q[1-4]|J[1-2]|F1)[^:]*:\s+([0-9.]+)\s+ms", re.M)


def fit_power_law(ns: list[int], ts: list[float]) -> dict[str, float]:
    """OLS fit of log(t) = a + alpha * log(N) on positive timings."""
    pts = [(n, t) for n, t in zip(ns, ts) if t is not None and t > 0]
    if len(pts) < 2:
        return {"alpha": float("nan"), "r2": float("nan"), "c": float("nan")}
    xs = [math.log(n) for n, _ in pts]
    ys = [math.log(t) for _, t in pts]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    syy = sum((y - my) ** 2 for y in ys)
    alpha = sxy / sxx if sxx > 0 else 0.0
    a = my - alpha * mx
    ss_res = sum((y - (a + alpha * x)) ** 2 for x, y in zip(xs, ys))
    r2 = 1.0 - (ss_res / syy) if syy > 0 else 1.0
    return {"alpha": round(alpha, 3), "r2": round(r2, 4), "c": math.exp(a)}


def classify_alpha(alpha: float) -> str:
    if math.isnan(alpha):
        return "N/A"
    if alpha < 0.75:
        return "sub-linear"
    if alpha < 1.12:
        return "O(N)"
    if alpha < 1.35:
        return "O(N log N)"
    if alpha < 1.75:
        return f"superlinear (~N^{alpha:.2f})"
    if alpha < 2.25:
        return "O(N^2)"
    return f"O(N^{alpha:.2f})"


def run_cmd(cmd: list[str], cwd: Path, timeout: float = 90.0, env: dict[str, str] | None = None) -> tuple[int, str, str, float]:
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout, p.stderr, time.perf_counter() - t0
    except subprocess.TimeoutExpired:
        return -124, "", f"timeout ({timeout}s)", timeout


def parse_kernel(suite: str, stdout: str) -> tuple[float | None, dict[str, float]]:
    if suite == "1brc":
        m = RE_1BRC.search(stdout)
        return (float(m.group(1)) if m else None), {}
    if suite == "pidigits":
        m = RE_ELAPSED_COL.search(stdout)
        return (float(m.group(1)) if m else None), {}
    if suite in ("fasta", "reverse_complement", "k_nucleotide"):
        m = RE_ELAPSED_EQ.search(stdout)
        return (float(m.group(1)) if m else None), {}
    if suite == "db-benchmark":
        stages = {k: float(v) / 1000.0 for k, v in RE_DB_MS.findall(stdout)}
        return (sum(stages.values()) if stages else None), stages
    raise ValueError(suite)


def make_variant(suite: str, impl: str, n: int) -> tuple[list[str], Path, dict[str, str] | None]:
    """Prepare/build variant for (suite, impl, n) and return (cmd, cwd, env)."""
    base_env = os.environ.copy()
    if suite == "1brc":
        data_rel = f"target/scale-measurements-{n}.txt"
        data_abs = ROOT / "1brc" / data_rel
        if not data_abs.exists():
            data_abs.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([PYTHON, "generate.py", str(n), str(data_abs)], cwd=ROOT / "1brc", check=True, stdout=subprocess.DEVNULL)
        if impl == "shiki-interp":
            return [SHIKI, "run", "onebrc.shiki", "--policy", "policy.json", "--", data_rel], ROOT / "1brc", base_env
        if impl == "shiki-native":
            out = WORK / "1brc_native"
            if not out.exists():
                rc, _, err, _ = run_cmd([SHIKI, "build", "onebrc.shiki", "--target", "native", "-o", str(out)], ROOT / "1brc", 180)
                if rc != 0:
                    raise RuntimeError(err)
            return [str(out), "--policy", "policy.json", "--", data_rel], ROOT / "1brc", base_env
        if impl == "shiki-wasi":
            cwasm = WORK / "1brc.cwasm"
            if not cwasm.exists():
                w = WORK / "1brc.wasm"
                rc, _, err, _ = run_cmd([SHIKI, "build", "onebrc.shiki", "--target", "wasm", "-o", str(w)], ROOT / "1brc", 180)
                if rc != 0:
                    raise RuntimeError(err)
                rc, _, err, _ = run_cmd([WASMTIME, "compile", *WASMTIME_FLAGS, str(w), "-o", str(cwasm)], ROOT / "1brc", 180)
                if rc != 0:
                    raise RuntimeError(err)
            return [
                WASMTIME, "run", "--allow-precompiled", *WASMTIME_FLAGS,
                f"--dir={ROOT / '1brc'}::/read", "--env=SHIKI_WASI_READ=3", "--env=SHIKI_WASI_CLOCK=1",
                str(cwasm), data_rel,
            ], ROOT / "1brc", base_env
        if impl == "go":
            out = WORK / "1brc_go"
            if not out.exists():
                subprocess.run(["go", "build", "-o", str(out), "./1brc/go/onebrc"], cwd=ROOT, check=True)
            return [str(out), data_rel], ROOT / "1brc", base_env
        if impl == "python":
            return [PYTHON, str(ROOT / "1brc/python/onebrc.py"), data_rel], ROOT / "1brc", base_env
        if impl == "pypy":
            return [PYPY, str(ROOT / "1brc/python/onebrc.py"), data_rel], ROOT / "1brc", base_env

    # Parameterized suites: replace size constant in a temporary copy inside target/scaling_work
    sdir = WORK / suite / f"n_{n}"
    sdir.mkdir(parents=True, exist_ok=True)

    if suite == "db-benchmark":
        shiki_src = (ROOT / "db-benchmark/db_benchmark.shiki").read_text().replace("const N_ROWS: Int = 1000000", f"const N_ROWS: Int = {n}", 1)
        go_src = (ROOT / "db-benchmark/go/db_benchmark/main.go").read_text().replace("nRows     = 1000000", f"nRows     = {n}", 1)
        py_src = (ROOT / "db-benchmark/python/db_benchmark.py").read_text().replace("N_ROWS = 1000000", f"N_ROWS = {n}", 1)
        shiki_file = sdir / "db_benchmark.shiki"
        py_file = sdir / "db_benchmark.py"
        go_dir = sdir / "go_pkg"
        go_dir.mkdir(exist_ok=True)
        shiki_file.write_text(shiki_src)
        py_file.write_text(py_src)
        (go_dir / "main.go").write_text(go_src)
        py_env = base_env
    else:
        # CLBG suites
        default_n = {"pidigits": 10000, "fasta": 50000, "reverse_complement": 50000, "k_nucleotide": 25000}[suite]
        shutil.copy2(ROOT / "clbg/fasta_lib.shiki", sdir / "fasta_lib.shiki")
        shiki_src = (ROOT / f"clbg/{suite}.shiki").read_text().replace(f"let n = {default_n}", f"let n = {n}", 1)
        go_src = (ROOT / f"clbg/go/{suite}/main.go").read_text().replace(f"n := {default_n}", f"n := {n}", 1)
        py_src = (ROOT / f"clbg/python/{suite}.py").read_text().replace(f"n = {default_n}", f"n = {n}", 1)
        shiki_file = sdir / f"{suite}.shiki"
        py_file = sdir / f"{suite}.py"
        go_dir = sdir / "go_pkg"
        go_dir.mkdir(exist_ok=True)
        shiki_file.write_text(shiki_src)
        py_file.write_text(py_src)
        (go_dir / "main.go").write_text(go_src)
        py_env = base_env.copy()
        py_env["PYTHONPATH"] = str(ROOT / "clbg/python") + (":" + py_env["PYTHONPATH"] if py_env.get("PYTHONPATH") else "")

    if impl == "shiki-interp":
        return [SHIKI, "run", str(shiki_file)], sdir, base_env
    if impl == "shiki-native":
        out = sdir / f"{suite}_native"
        rc, _, err, _ = run_cmd([SHIKI, "build", str(shiki_file), "--target", "native", "-o", str(out)], sdir, 180)
        if rc != 0:
            raise RuntimeError(err)
        return [str(out)], sdir, base_env
    if impl == "shiki-wasi":
        w = sdir / f"{suite}.wasm"
        cw = sdir / f"{suite}.cwasm"
        rc, _, err, _ = run_cmd([SHIKI, "build", str(shiki_file), "--target", "wasm", "-o", str(w)], sdir, 180)
        if rc != 0:
            raise RuntimeError(err)
        rc, _, err, _ = run_cmd([WASMTIME, "compile", *WASMTIME_FLAGS, str(w), "-o", str(cw)], sdir, 180)
        if rc != 0:
            raise RuntimeError(err)
        return [WASMTIME, "run", "--allow-precompiled", *WASMTIME_FLAGS, "--env=SHIKI_WASI_CLOCK=1", str(cw)], sdir, base_env
    if impl == "go":
        out = sdir / f"{suite}_go"
        rel = "./" + str(go_dir.relative_to(ROOT))
        subprocess.run(["go", "build", "-o", str(out), rel], cwd=ROOT, check=True)
        return [str(out)], sdir, base_env
    if impl == "python":
        return [PYTHON, str(py_file)], sdir, py_env
    if impl == "pypy":
        return [PYPY, str(py_file)], sdir, py_env
    raise ValueError(impl)


SUITES: dict[str, dict] = {
    "1brc": {
        "ns": [50_000, 100_000, 250_000, 500_000, 1_000_000, 2_000_000],
        "wasi_ns": [50_000, 100_000, 250_000, 500_000, 1_000_000, 2_000_000],
        "expected": "O(N)",
    },
    "db-benchmark": {
        "ns": [50_000, 100_000, 250_000, 500_000, 1_000_000],
        "wasi_ns": [50_000, 100_000, 250_000, 500_000, 1_000_000],
        "expected": "O(N) ~ O(N log N)",
    },
    "pidigits": {
        "ns": [500, 1_000, 2_000, 4_000, 8_000, 10_000],
        "wasi_ns": [250, 500, 1_000, 2_000],
        "expected": "O(N^2)",
    },
    "reverse_complement": {
        "ns": [2_000, 5_000, 10_000, 20_000, 50_000],
        "wasi_ns": [2_000, 5_000, 10_000, 20_000, 50_000],
        "expected": "O(N)",
    },
    "k_nucleotide": {
        "ns": [1_000, 2_500, 5_000, 10_000, 25_000],
        "wasi_ns": [500, 1_000, 2_500, 5_000],
        "expected": "O(N) ~ O(N log N)",
    },
    "fasta": {
        "ns": [5_000, 10_000, 25_000, 50_000, 100_000],
        "wasi_ns": [5_000, 10_000, 25_000, 50_000, 100_000],
        "expected": "O(N)",
    },
}

IMPLS = ["shiki-interp", "shiki-native", "shiki-wasi", "go", "python", "pypy"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suites", default=",".join(SUITES.keys()))
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=float, default=60.0)
    args = ap.parse_args()

    WORK.mkdir(parents=True, exist_ok=True)
    out_path = Path(args.out)
    results = json.loads(out_path.read_text()) if out_path.exists() else {}

    for suite in [s.strip() for s in args.suites.split(",") if s.strip()]:
        cfg = SUITES[suite]
        results[suite] = {"expected": cfg["expected"], "impls": {}}
        print(f"\n=== SCALING: {suite} (expected {cfg['expected']}) ===", flush=True)
        for impl in IMPLS:
            ns = cfg["wasi_ns"] if impl == "shiki-wasi" else cfg["ns"]
            points = []
            for n in ns:
                try:
                    cmd, cwd, env = make_variant(suite, impl, n)
                except Exception as exc:
                    print(f"  [{suite}/{impl}] N={n}: BUILD ERR: {exc}", file=sys.stderr, flush=True)
                    points.append({"n": n, "t": None, "err": str(exc)})
                    continue
                rc, stdout, stderr, wall = run_cmd(cmd, cwd, timeout=args.timeout, env=env)
                if rc != 0:
                    print(f"  [{suite}/{impl}] N={n}: RC={rc} ({stderr.strip()[:120]})", file=sys.stderr, flush=True)
                    points.append({"n": n, "t": None, "rc": rc})
                    break
                kt, stages = parse_kernel(suite, stdout)
                t_val = kt if kt is not None else wall
                points.append({"n": n, "t": round(t_val, 6), "wall": round(wall, 6), "stages": stages})
                print(f"  [{suite}/{impl}] N={n:>9d} -> kernel={t_val:.4f}s (wall={wall:.4f}s)", flush=True)
            # Fit on points with t >= 0.002s (if >= 3 such points) to avoid timer-resolution floor noise
            fit_pts = [p for p in points if p.get("t") is not None and p["t"] >= 0.002]
            if len(fit_pts) < 3:
                fit_pts = [p for p in points if p.get("t") is not None and p["t"] > 0]
            fit = fit_power_law([p["n"] for p in fit_pts], [p["t"] for p in fit_pts])
            results[suite]["impls"][impl] = {
                "points": points,
                "fit": fit,
                "class": classify_alpha(fit["alpha"]),
            }
            print(f"  => {impl:12s}: alpha={fit['alpha']:.3f} (R^2={fit['r2']:.4f}) -> {classify_alpha(fit['alpha'])}", flush=True)
            out_path.write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
