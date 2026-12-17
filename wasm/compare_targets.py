#!/usr/bin/env python3
"""Compare Shiki benchmark execution across Interpreter, Native AOT, and Wasm (WASI)."""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIKI = os.environ.get("SHIKI", "shiki")
WASMTIME = shutil.which("wasmtime")
OUT_DIR = Path(__file__).resolve().parent / "target"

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


def timed(cmd: list[str], cwd: Path) -> tuple[float, int, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    dt = time.perf_counter() - t0
    if proc.returncode != 0:
        sys.stderr.write(f"FAILED ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}\n")
    return dt, proc.returncode, proc.stdout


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

    rows = []
    for name, src, mode in BENCHMARKS:
        if filt and filt not in name.lower():
            continue
        slug = name.replace("/", "_")
        native_bin = OUT_DIR / f"{slug}_native"
        wasm_bin = OUT_DIR / f"{slug}.wasm"

        # 1. Interpreter
        interp_t, rc, out = timed([SHIKI, "run", str(src)], src.parent)
        interp_val = extract_metric(interp_t, rc, out, mode)

        # 2. Native AOT (build, then measure execution)
        _, b_rc, _ = timed([SHIKI, "build", str(src), "--target", "native", "-o", str(native_bin)], src.parent)
        native_val = "ERR"
        if b_rc == 0:
            nt, n_rc, n_out = timed([str(native_bin)], src.parent)
            native_val = extract_metric(nt, n_rc, n_out, mode)

        # 3. Wasm (build .wasm, then run with wasmtime if available, else `shiki run --target wasm`)
        _, w_brc, _ = timed([SHIKI, "build", str(src), "--target", "wasm", "-o", str(wasm_bin)], src.parent)
        wasm_val = "ERR"
        wasm_kb = "-"
        if w_brc == 0 and wasm_bin.exists():
            wasm_kb = f"{wasm_bin.stat().st_size / 1024:.0f} KiB"
            if WASMTIME:
                wt, w_rc, w_out = timed([WASMTIME, str(wasm_bin)], src.parent)
            else:
                wt, w_rc, w_out = timed([SHIKI, "run", str(src), "--target", "wasm"], src.parent)
            wasm_val = extract_metric(wt, w_rc, w_out, mode)

        rows.append((name, interp_val, native_val, wasm_val, wasm_kb))

    runner = "Wasm (wasmtime)" if WASMTIME else "Wasm (shiki run)"
    print(f"| Benchmark | Interpreter | Native AOT | {runner} | Wasm Size |")
    print("| :--- | ---: | ---: | ---: | ---: |")
    for name, it, nt, wt, sz in rows:
        print(f"| {name} | {it} | {nt} | {wt} | {sz} |")
    print()
    print("Note: `scimark/scimark` reports adaptive throughput in MFLOPS (higher is better); all other benchmarks report fixed-work wall time (lower is better).")


if __name__ == "__main__":
    main()
