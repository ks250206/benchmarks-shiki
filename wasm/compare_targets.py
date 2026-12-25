#!/usr/bin/env python3
"""Compare Shiki benchmark execution across Interpreter, Native AOT, and Wasm (WASI)."""

from __future__ import annotations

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

# How WASI (`wasm` / `wasip2`) is measured, best first (override with WASM_RUNNER=cli|python|shiki):
#   cli    - `wasmtime compile` once, then time `wasmtime run --allow-precompiled` (execution only)
#   python - the `wasmtime` Python package via run_wasm.py; its own timing excludes compilation
#   shiki  - `shiki run --target <target>`; includes the Wasm build, compilation and start-up
WASMTIME = shutil.which("wasmtime")
HAVE_WASMTIME_PY = importlib.util.find_spec("wasmtime") is not None
WASM_TIMING_RE = re.compile(r"WASM_TIMING compile=([0-9.]+)s run=([0-9.]+)s")
# Shiki v0.10.0 direct WASI Preview 1 & Preview 2 modules require Wasmtime 51+ with GC,
# function-references, exceptions, and an 8 MiB Wasm stack (see shiki-lang ADR 0373).
WASMTIME_FLAGS = ["-W", "gc=y,function-references=y,exceptions=y,max-wasm-stack=8388608"]
WASMTIME_ENV = ["--env=SHIKI_WASI_CLOCK=1"]
RUN_TIMEOUT = float(os.environ.get("WASM_TIMEOUT", "120"))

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


def timed(cmd: list[str], cwd: Path, timeout: float | None = None, quiet_error: bool = False) -> tuple[float, int, str, str]:
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return (timeout or 0.0), -124, "", f"timed out after {timeout:.0f}s"
    dt = time.perf_counter() - t0
    if proc.returncode != 0 and not quiet_error:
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
    "cli": "wasmtime, run only",
    "python": "wasmtime-py, run only",
    "shiki": "shiki run, incl. build",
}


def run_wasi(runner: str, target: str, src: Path, wasm_bin: Path) -> tuple[float, int, str]:
    """Return (seconds, returncode, stdout) for one WASI (`wasm` or `wasip2`) execution."""
    if runner == "cli":
        cwasm = wasm_bin.with_suffix(".cwasm")
        _, c_rc, _, _ = timed([WASMTIME, "compile", *WASMTIME_FLAGS, str(wasm_bin), "-o", str(cwasm)], src.parent)
        if c_rc != 0:
            return 0.0, c_rc, ""
        dt, rc, out, _ = timed(
            [WASMTIME, "run", "--allow-precompiled", *WASMTIME_FLAGS, *WASMTIME_ENV, str(cwasm)],
            src.parent,
            timeout=RUN_TIMEOUT,
        )
        return dt, rc, out
    if runner == "python" and target == "wasm":
        dt, rc, out, err = timed([sys.executable, str(RUN_WASM), str(wasm_bin)], src.parent, timeout=RUN_TIMEOUT)
        m = WASM_TIMING_RE.search(err)
        if rc == 0 and not m:
            sys.stderr.write(f"run_wasm.py printed no timing for {wasm_bin}\n")
            return dt, 1, out
        return (float(m.group(2)) if m else dt), rc, out
    dt, rc, out, _ = timed([SHIKI, "run", str(src), "--target", target], src.parent, timeout=RUN_TIMEOUT)
    return dt, rc, out


def extract_metric(dt: float, rc: int, stdout: str, mode: str) -> str:
    if rc == -124:
        return f"TIMEOUT (>{RUN_TIMEOUT:.0f}s)"
    if rc != 0:
        return "ERR"
    if mode == "scimark_mflops":
        m = SCIMARK_RE.search(stdout)
        return f"{float(m.group(1)):.2f} MFLOPS" if m else "ERR (no score)"
    return f"{dt:.3f}s"


def fmt_size(path: Path) -> str:
    return f"{path.stat().st_size / 1024:.0f} KiB" if path.exists() else "-"


def main() -> None:
    filt = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    runner = wasm_runner()

    wasi_note = RUNNER_LABEL[runner]
    print(f"| Benchmark | Interpreter | Native AOT | WASI p1 ({wasi_note}) | p1 Size | WASI p2 ({wasi_note}) | p2 Size | WasmGC | GC Size |", flush=True)
    print("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |", flush=True)

    for name, src, mode in BENCHMARKS:
        if filt and filt not in name.lower():
            continue
        slug = name.replace("/", "_")
        native_bin = OUT_DIR / f"{slug}_native"
        wasm_bin = OUT_DIR / f"{slug}.wasm"
        wasip2_bin = OUT_DIR / f"{slug}.wasip2.wasm"
        wasmgc_bin = OUT_DIR / f"{slug}.wasmgc.wasm"

        # 1. Interpreter
        interp_t, rc, out, _ = timed([SHIKI, "run", str(src)], src.parent, timeout=RUN_TIMEOUT)
        interp_val = extract_metric(interp_t, rc, out, mode)

        # 2. Native AOT (build, then measure execution)
        _, b_rc, _, _ = timed([SHIKI, "build", str(src), "--target", "native", "-o", str(native_bin)], src.parent)
        native_val = "ERR"
        if b_rc == 0:
            nt, n_rc, n_out, _ = timed([str(native_bin)], src.parent, timeout=RUN_TIMEOUT)
            native_val = extract_metric(nt, n_rc, n_out, mode)

        # 3. WASI Preview 1 (`--target wasm`)
        _, w1_brc, _, _ = timed([SHIKI, "build", str(src), "--target", "wasm", "-o", str(wasm_bin)], src.parent)
        w1_val = "ERR"
        w1_kb = "-"
        if w1_brc == 0 and wasm_bin.exists():
            w1_kb = fmt_size(wasm_bin)
            wt, w_rc, w_out = run_wasi(runner, "wasm", src, wasm_bin)
            w1_val = extract_metric(wt, w_rc, w_out, mode)

        # 4. WASI Preview 2 (`--target wasip2`)
        _, w2_brc, _, _ = timed([SHIKI, "build", str(src), "--target", "wasip2", "-o", str(wasip2_bin)], src.parent)
        w2_val = "ERR"
        w2_kb = "-"
        if w2_brc == 0 and wasip2_bin.exists():
            w2_kb = fmt_size(wasip2_bin)
            wt2, w2_rc, w2_out = run_wasi(runner, "wasip2", src, wasip2_bin)
            w2_val = extract_metric(wt2, w2_rc, w2_out, mode)

        # 5. WasmGC (`--target wasm-gc`, pure sync kernels only)
        _, gc_brc, _, gc_err = timed(
            [SHIKI, "build", str(src), "--target", "wasm-gc", "-o", str(wasmgc_bin)],
            src.parent,
            quiet_error=True,
        )
        gc_val = "N/A"
        gc_kb = "-"
        if gc_brc == 0 and wasmgc_bin.exists():
            gc_kb = fmt_size(wasmgc_bin)
            gct, gc_rc, gc_out, _ = timed([SHIKI, "run", str(src), "--target", "wasm-gc"], src.parent, timeout=RUN_TIMEOUT)
            gc_val = extract_metric(gct, gc_rc, gc_out, mode)
        elif "SHK-B001" not in gc_err:
            sys.stderr.write(f"FAILED wasm-gc build for {name}:\n{gc_err}\n")
            gc_val = "ERR"

        print(f"| {name} | {interp_val} | {native_val} | {w1_val} | {w1_kb} | {w2_val} | {w2_kb} | {gc_val} | {gc_kb} |", flush=True)

    print()
    print("Note: `scimark/scimark` reports adaptive throughput in MFLOPS (higher is better); all other benchmarks report fixed-work wall time (lower is better).")
    print("Interpreter = `shiki run` (includes parsing and type checking); Native AOT = the built binary (build excluded).")
    if runner == "shiki":
        print("WASI p1/p2 = `shiki run --target wasm|wasip2`, which includes the Wasm build and module compilation. "
              "Install the `wasmtime` CLI (v51+) or `pip install wasmtime` to time execution only.")
    else:
        print("WASI p1/p2 = execution only with Wasmtime 51+ (`-W gc=y,function-references=y,exceptions=y,max-wasm-stack=8388608 --env=SHIKI_WASI_CLOCK=1`); build and Cranelift compilation excluded.")
    print("WasmGC = `shiki run --target wasm-gc` on Node.js 24+ (`N/A` where `async` / `Clock` is unsupported by WasmGC).")


if __name__ == "__main__":
    main()
