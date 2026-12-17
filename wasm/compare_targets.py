#!/usr/bin/env python3
"""Compare Shiki benchmark execution across Interpreter, Native AOT, and Wasm (WASI)."""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIKI = os.environ.get("SHIKI", "shiki")
OUT_DIR = Path(__file__).resolve().parent / "target"
RUN_WASM = Path(__file__).resolve().parent / "run_wasm.py"

# How the Wasm column is measured, best first (override with WASM_RUNNER=cli|python|shiki):
#   cli    - `wasmtime compile` once, then time `wasmtime run --allow-precompiled` (execution only)
#   python - the `wasmtime` Python package via run_wasm.py; its own timing excludes compilation
#   shiki  - `shiki run --target wasm`; includes the Wasm build, compilation and start-up
WASMTIME = shutil.which("wasmtime")
HAVE_WASMTIME_PY = importlib.util.find_spec("wasmtime") is not None
WASM_TIMING_RE = re.compile(r"WASM_TIMING compile=([0-9.]+)s run=([0-9.]+)s")

# (name, source_path, metric_mode)
# metric_mode: "time" for fixed-work wall time (lower is better),
#              "scimark_mflops" for adaptive SciMark 2.0 composite MFLOPS (higher is better).
BENCHMARKS = [
    ("wasm/wasm_micro", ROOT / "wasm" / "wasm_micro.shiki", "time"),
    ("scimark/scimark", ROOT / "scimark" / "scimark.shiki", "scimark_mflops"),
    ("scimark/julia_micro", ROOT / "scimark" / "julia_micro.shiki", "time"),
    ("adbench/adbench", ROOT / "adbench" / "adbench.shiki", "time"),
    ("clbg/pidigits", ROOT / "clbg" / "pidigits.shiki", "time"),
    ("clbg/fasta", ROOT / "clbg" / "fasta.shiki", "time"),
    ("clbg/reverse_complement", ROOT / "clbg" / "reverse_complement.shiki", "time"),
    ("clbg/k_nucleotide", ROOT / "clbg" / "k_nucleotide.shiki", "time"),
    ("clbg/regex_redux", ROOT / "clbg" / "regex_redux.shiki", "time"),
    ("db-benchmark", ROOT / "db-benchmark" / "db_benchmark.shiki", "time"),
]

SCIMARK_RE = re.compile(r"Composite Score:\s+([0-9.]+)\s+MFLOPS")


def timed(cmd: list[str], cwd: Path) -> tuple[float, int, str, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    dt = time.perf_counter() - t0
    if proc.returncode != 0:
        sys.stderr.write(f"FAILED ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}\n")
    return dt, proc.returncode, proc.stdout, proc.stderr


def wasm_runner() -> str:
    choice = os.environ.get("WASM_RUNNER", "").strip().lower()
    if choice in ("cli", "python", "shiki"):
        if choice == "cli" and not WASMTIME:
            sys.exit("WASM_RUNNER=cli but `wasmtime` is not on PATH")
        if choice == "python" and not HAVE_WASMTIME_PY:
            sys.exit("WASM_RUNNER=python but the `wasmtime` Python package is not installed (pip install wasmtime)")
        return choice
    if choice:
        sys.exit(f"unknown WASM_RUNNER={choice!r} (use cli, python or shiki)")
    if WASMTIME:
        return "cli"
    if HAVE_WASMTIME_PY:
        return "python"
    return "shiki"


RUNNER_LABEL = {
    "cli": "Wasm (wasmtime, run only)",
    "python": "Wasm (wasmtime-py, run only)",
    "shiki": "Wasm (shiki run, incl. build)",
}


def run_wasm(runner: str, src: Path, wasm_bin: Path) -> tuple[float, int, str]:
    """Return (seconds, returncode, stdout) for one Wasm execution."""
    if runner == "cli":
        cwasm = wasm_bin.with_suffix(".cwasm")
        _, c_rc, _, _ = timed([WASMTIME, "compile", str(wasm_bin), "-o", str(cwasm)], src.parent)
        if c_rc != 0:
            return 0.0, c_rc, ""
        dt, rc, out, _ = timed([WASMTIME, "run", "--allow-precompiled", str(cwasm)], src.parent)
        return dt, rc, out
    if runner == "python":
        dt, rc, out, err = timed([sys.executable, str(RUN_WASM), str(wasm_bin)], src.parent)
        m = WASM_TIMING_RE.search(err)
        if rc == 0 and not m:
            sys.stderr.write(f"run_wasm.py printed no timing for {wasm_bin}\n")
            return dt, 1, out
        return (float(m.group(2)) if m else dt), rc, out
    dt, rc, out, _ = timed([SHIKI, "run", str(src), "--target", "wasm"], src.parent)
    return dt, rc, out


def extract_metric(dt: float, rc: int, stdout: str, mode: str) -> str:
    if rc != 0:
        return "ERR"
    if mode == "scimark_mflops":
        m = SCIMARK_RE.search(stdout)
        return f"{float(m.group(1)):.2f} MFLOPS" if m else "ERR (no score)"
    return f"{dt:.3f}s"


def main() -> None:
    filt = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    runner = wasm_runner()

    rows = []
    for name, src, mode in BENCHMARKS:
        if filt and filt not in name.lower():
            continue
        slug = name.replace("/", "_")
        native_bin = OUT_DIR / f"{slug}_native"
        wasm_bin = OUT_DIR / f"{slug}.wasm"

        # 1. Interpreter
        interp_t, rc, out, _ = timed([SHIKI, "run", str(src)], src.parent)
        interp_val = extract_metric(interp_t, rc, out, mode)

        # 2. Native AOT (build, then measure execution)
        _, b_rc, _, _ = timed([SHIKI, "build", str(src), "--target", "native", "-o", str(native_bin)], src.parent)
        native_val = "ERR"
        if b_rc == 0:
            nt, n_rc, n_out, _ = timed([str(native_bin)], src.parent)
            native_val = extract_metric(nt, n_rc, n_out, mode)

        # 3. Wasm (build .wasm outside the timer, then time execution with the chosen runner)
        _, w_brc, _, _ = timed([SHIKI, "build", str(src), "--target", "wasm", "-o", str(wasm_bin)], src.parent)
        wasm_val = "ERR"
        wasm_kb = "-"
        if w_brc == 0 and wasm_bin.exists():
            wasm_kb = f"{wasm_bin.stat().st_size / 1024:.0f} KiB"
            wt, w_rc, w_out = run_wasm(runner, src, wasm_bin)
            wasm_val = extract_metric(wt, w_rc, w_out, mode)

        rows.append((name, interp_val, native_val, wasm_val, wasm_kb))

    print(f"| Benchmark | Interpreter | Native AOT | {RUNNER_LABEL[runner]} | Wasm Size |")
    print("| :--- | ---: | ---: | ---: | ---: |")
    for name, it, nt, wt, sz in rows:
        print(f"| {name} | {it} | {nt} | {wt} | {sz} |")
    print()
    print("Note: `scimark/scimark` reports adaptive throughput in MFLOPS (higher is better); all other benchmarks report fixed-work wall time (lower is better).")
    print("Interpreter = `shiki run` (includes parsing and type checking); Native AOT = the built binary (build excluded).")
    if runner == "shiki":
        print("Wasm = `shiki run --target wasm`, which includes the Wasm build and module compilation. "
              "Install the `wasmtime` CLI or `pip install wasmtime` to time execution only.")
    else:
        print("Wasm = execution only: the `shiki build --target wasm` step and Cranelift compilation of the module are excluded.")


if __name__ == "__main__":
    main()
