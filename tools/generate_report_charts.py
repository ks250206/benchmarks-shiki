#!/usr/bin/env python3
"""Generate publication-quality charts for the 2026-12-25 Shiki v0.10.0 benchmark report."""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "reports" / "figures" / "2026-12-25"
FIG_DIR.mkdir(parents=True, exist_ok=True)

SCALING_DATA = json.loads(Path("/tmp/scaling_v010.json").read_text())

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
    "figure.facecolor": "white",
    "axes.facecolor": "#fafafa",
})

COLORS = {
    "shiki-interp": "#6366f1",     # indigo
    "shiki-native": "#2563eb",     # vivid blue
    "shiki-wasi": "#f59e0b",       # amber
    "shiki-wasip2": "#d97706",     # dark amber
    "shiki-wasmgc": "#ec4899",     # pink
    "go": "#00add8",               # go cyan
    "moonbit-native": "#9333ea",   # purple
    "moonbit-wasm-gc": "#c026d3",  # fuchsia
    "moonbit-wasm": "#f43f5e",     # rose
    "node": "#65a30d",             # lime green (Node.js)
    "python": "#64748b",           # slate
    "pypy": "#10b981",             # emerald
}

LABELS = {
    "shiki-interp": "Shiki Interp",
    "shiki-native": "Shiki Native",
    "shiki-wasi": "Shiki WASI p1",
    "shiki-wasip2": "Shiki WASI p2",
    "shiki-wasmgc": "Shiki WasmGC",
    "go": "Go 1.24",
    "moonbit-native": "MoonBit Native",
    "moonbit-wasm-gc": "MoonBit Wasm-GC",
    "moonbit-wasm": "MoonBit Wasm",
    "node": "Node.js 24",
    "python": "CPython 3.12",
    "pypy": "PyPy 7.3",
}


def chart_01_lang_comparison() -> None:
    # (label, shiki_interp, shiki_native, go, mbt_native, node, cpython, pypy, higher_is_better)
    rows = [
        ("wasm_micro", 2.508, 0.430, 0.084, 0.095, 0.325, 3.819, 0.426, False),
        ("scimark (MFLOPS)", 36.34, 148.26, 1019.26, 865.66, 591.36, 19.35, 422.70, True),
        ("julia_micro", 3.408, 0.798, 0.166, 0.059, 0.381, 9.017, 0.500, False),
        ("adbench", 0.946, 0.091, 0.022, 0.015, 0.168, 0.313, 0.445, False),
        ("pidigits (10k)", 5.973, 15.253, 4.975, 5.570, 16.772, 9.327, 8.390, False),
        ("fasta", 1.409, 0.094, 0.014, 0.016, 0.120, 0.233, 0.141, False),
        ("reverse_comp", 1.533, 0.185, 0.018, 0.023, 0.155, 0.235, 0.164, False),
        ("k_nucleotide", 3.250, 1.956, 0.088, 0.130, 0.259, 0.525, 0.313, False),
        ("regex_redux", 1.365, 0.065, 0.294, 1.541, 0.124, 0.225, 0.232, False),
        ("db-bench (1M)", 11.589, 3.677, 0.947, 1.521, 1.612, 6.734, 2.604, False),
        ("1brc (100k)", 1.933, 0.315, 0.011, 0.017, 0.117, 0.146, 0.103, False),
        ("1brc (1M)", 3.767, 3.171, 0.068, 0.139, 0.442, 1.186, 0.376, False),
    ]

    names = [r[0] for r in rows]
    impl_keys = ["shiki-interp", "shiki-native", "go", "moonbit-native", "node", "pypy"]
    speedups = {k: [] for k in impl_keys}
    for _, si, sn, go, mbt, nd, py, pp, hib in rows:
        vals = {
            "shiki-interp": si,
            "shiki-native": sn,
            "go": go,
            "moonbit-native": mbt,
            "node": nd,
            "pypy": pp,
        }
        for k in impl_keys:
            sp = (vals[k] / py) if hib else (py / vals[k])
            speedups[k].append(sp)

    fig, ax = plt.subplots(figsize=(15.0, 6.4))
    x = np.arange(len(names))
    w = 0.135
    for idx, k in enumerate(impl_keys):
        offset = (idx - 2.5) * w
        bars = ax.bar(
            x + offset,
            speedups[k],
            width=w,
            label=LABELS[k],
            color=COLORS[k],
            edgecolor="white",
            linewidth=0.4,
        )
        if k == "shiki-native":
            for b in bars:
                h = b.get_height()
                ax.annotate(
                    f"{h:.1f}x",
                    (b.get_x() + b.get_width() / 2, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=7.0,
                    fontweight="bold",
                    color="#1e3a8a",
                )

    ax.axhline(1.0, color="#334155", linestyle="-", linewidth=1.3, label="CPython 3.12 baseline (1.0x)")
    ax.set_yscale("log")
    ax.set_ylim(0.05, 320)
    ax.set_ylabel("Speedup vs CPython 3.12 (log scale, higher is faster)")
    ax.set_title("Shiki v0.10.0 vs Go / MoonBit Native / Node.js 24 / CPython / PyPy (Best of 3 Runs)")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=26, ha="right")
    ax.legend(loc="upper right", ncol=4, fontsize=8.8, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "01_lang_comparison.png", dpi=160)
    plt.close(fig)


def chart_02_wasm_targets() -> None:
    # (name, interp, native, wasi_p1, p1_kb, wasi_p2, p2_kb, higher_is_better)
    rows = [
        ("wasm_micro", 2.553, 0.529, 0.430, 61, 0.311, 66, False),
        ("scimark", 35.32, 146.68, 202.90, 216, 191.49, 223, True),
        ("julia_micro", 4.598, 0.772, 0.713, 137, 0.762, 143, False),
        ("adbench", 1.216, 0.186, 0.055, 696, 0.056, 702, False),
        ("fasta", 1.386, 0.095, 0.164, 82, 0.157, 88, False),
        ("reverse_comp", 1.501, 0.187, 19.160, 134, 18.721, 140, False),
        ("k_nucleotide", 4.689, 1.996, None, 157, None, 163, False),
        ("regex_redux", 1.336, 0.065, 0.260, 6145, 0.273, 6152, False),
        ("pidigits (10k)", 6.079, 16.140, None, 6142, None, 6149, False),
        ("db-bench (1M)", 11.393, 3.772, 15.882, 521, 15.819, 527, False),
        ("1brc (1M)", 3.767, 3.171, 2.260, 257, 2.252, 273, False),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.8), gridspec_kw={"width_ratios": [1.35, 1.0]})

    names = [r[0] for r in rows]
    y = np.arange(len(names))
    h = 0.26

    interp_rel, p1_rel, p2_rel = [], [], []
    for _, it, nt, w1, _, w2, _, hib in rows:
        interp_rel.append((it / nt) if hib else (nt / it))
        p1_rel.append(((w1 / nt) if hib else (nt / w1)) if w1 is not None else 0.0)
        p2_rel.append(((w2 / nt) if hib else (nt / w2)) if w2 is not None else 0.0)

    ax1.barh(y + h, interp_rel, height=h, color=COLORS["shiki-interp"], label="Interpreter")
    ax1.barh(y, p1_rel, height=h, color=COLORS["shiki-wasi"], label="WASI p1 (Wasmtime 51)")
    ax1.barh(y - h, p2_rel, height=h, color=COLORS["shiki-wasip2"], label="WASI p2 (Wasmtime 51)")
    ax1.axvline(1.0, color=COLORS["shiki-native"], linestyle="-", linewidth=1.6, label="Native AOT baseline (1.0x)")

    for i, r in enumerate(rows):
        if r[3] is None:
            ax1.text(0.012, i, "TIMEOUT (>60s)", va="center", ha="left", fontsize=8, color="#b91c1c", fontweight="bold")
        elif r[0] == "wasm_micro":
            ax1.scatter([0.529 / 0.420], [i], color=COLORS["shiki-wasmgc"], s=60, zorder=5, label="WasmGC steady (Node 24)")

    ax1.set_xscale("log")
    ax1.set_xlim(0.008, 6.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Relative Speed vs Shiki Native AOT (log scale, >1.0x = faster than Native)")
    ax1.set_title("Target Speed vs Native AOT (Shiki v0.10.0)")
    ax1.legend(loc="lower right", fontsize=8.5, frameon=True, facecolor="white")

    p1_sizes = [r[4] for r in rows]
    p2_sizes = [r[6] for r in rows]
    ax2.barh(y - 0.16, p1_sizes, height=0.32, color=COLORS["shiki-wasi"], label="WASI p1 (.wasm)")
    ax2.barh(y + 0.16, p2_sizes, height=0.32, color=COLORS["shiki-wasip2"], label="WASI p2 component (.wasm)")
    ax2.scatter([14], [0], color=COLORS["shiki-wasmgc"], s=65, zorder=5, label="WasmGC (14 KiB)")

    for i, sz in enumerate(p1_sizes):
        txt = f"{sz:,} KiB" if sz < 1024 else f"{sz/1024:.1f} MiB"
        ax2.text(sz * 1.12, i, txt, va="center", ha="left", fontsize=8, color="#334155")

    ax2.set_xscale("log")
    ax2.set_xlim(10, 22000)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlabel("Wasm Module Size (KiB, log scale)")
    ax2.set_title("Direct Wasm Binary Sizes (v0.10.0)")
    ax2.legend(loc="lower right", fontsize=8.5, frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "02_wasm_targets.png", dpi=160)
    plt.close(fig)


def chart_03_techempower() -> None:
    endpoints = ["/plaintext", "/json", "/db", "/fortunes"]
    data = {
        "shiki-interp": [23354, 22545, 3317, 2665],
        "shiki-native": [42610, 35841, 4501, 2235],
        "go": [59558, 58903, 23023, 10450],
        "node": [16223, 15651, 8506, 5802],
        "python": [4687, 4052, 2113, 666],
        "pypy": [8139, 9730, 6354, 2064],
    }

    fig, ax = plt.subplots(figsize=(12.5, 5.4))
    x = np.arange(len(endpoints))
    keys = ["shiki-interp", "shiki-native", "go", "node", "python", "pypy"]
    w = 0.135
    for idx, k in enumerate(keys):
        offset = (idx - 2.5) * w
        bars = ax.bar(x + offset, data[k], width=w, label=LABELS[k], color=COLORS[k], edgecolor="white")
        for b in bars:
            h = b.get_height()
            label = f"{h/1000:.1f}k" if h >= 1000 else f"{h}"
            ax.annotate(
                label,
                (b.get_x() + b.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.2,
                rotation=0,
            )

    ax.set_ylabel("Throughput (req/s, higher is better)")
    ax.set_title("TechEmpower Web Benchmark (wrk -t4 -c32 -d5s) — Shiki v0.10.0 vs Go / Node.js 24 / Python")
    ax.set_xticks(x)
    ax.set_xticklabels(endpoints, fontsize=11, fontweight="bold")
    ax.set_ylim(0, 68000)
    ax.legend(loc="upper right", ncol=3, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "03_techempower_wrk.png", dpi=160)
    plt.close(fig)


def chart_06_wasm_shiki_vs_moonbit() -> None:
    # Head-to-head Wasm comparison: Shiki WASI p1/p2 vs MoonBit wasm-gc & wasm (linear memory)
    # (name, shiki_p1, shiki_p1_kb, mbt_gc, mbt_gc_kb, mbt_wasm, mbt_wasm_kb, higher_is_better)
    rows = [
        ("wasm_micro", 0.430, 61.0, 0.189, 6.7, 0.311, 8.6, False),
        ("scimark (MFLOPS)", 202.90, 216.0, 713.31, 18.3, 494.21, 20.4, True),
        ("julia_micro", 0.713, 137.0, 0.208, 9.6, 0.534, 12.8, False),
        ("adbench", 0.055, 696.0, 0.072, 35.9, 0.074, 43.6, False),
        ("fasta", 0.164, 82.0, 0.038, 8.8, 0.042, 11.2, False),
        ("reverse_comp", 19.160, 134.0, 0.059, 10.6, 0.071, 14.1, False),
        ("k_nucleotide", None, 157.0, 0.241, 15.3, 0.228, 19.7, False),
        ("regex_redux", 0.260, 6145.0, 0.871, 189.6, 4.470, 167.2, False),
        ("pidigits (10k)", None, 6142.0, 26.077, 14.0, 14.287, 20.6, False),
        ("db-bench (1M)", 15.882, 521.0, 2.092, 28.8, 3.473, 33.2, False),
        ("1brc (1M)", 2.260, 257.0, 13.069, 25.7, 0.530, 36.5, False),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 6.0), gridspec_kw={"width_ratios": [1.3, 1.0]})

    names = [r[0] for r in rows]
    y = np.arange(len(names))
    h = 0.26

    # Left: Speed normalized to MoonBit wasm (linear memory) = 1.0x (>1.0x means FASTER than MoonBit wasm)
    shiki_rel, gc_rel, wasm_rel = [], [], []
    for _, sp1, _, mgc, _, mw, _, hib in rows:
        wasm_rel.append(1.0)
        gc_rel.append((mgc / mw) if hib else (mw / mgc))
        if sp1 is None:
            shiki_rel.append(0.0)
        else:
            shiki_rel.append((sp1 / mw) if hib else (mw / sp1))

    ax1.barh(y - h, shiki_rel, height=h, color=COLORS["shiki-wasi"], label="Shiki WASI p1 (Wasmtime 51)")
    ax1.barh(y, gc_rel, height=h, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC (moonrun)")
    ax1.barh(y + h, wasm_rel, height=h, color=COLORS["moonbit-wasm"], label="MoonBit Wasm linear (1.0x ref)")
    ax1.axvline(1.0, color="#475569", linestyle="--", linewidth=1.2)

    for i, r in enumerate(rows):
        if r[1] is None:
            ax1.text(0.005, i - h, "TIMEOUT (>60s)", va="center", ha="left", fontsize=7.5, color="#b91c1c", fontweight="bold")

    ax1.set_xscale("log")
    ax1.set_xlim(0.003, 30.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Relative Speed vs MoonBit Wasm linear (log scale, higher is faster)")
    ax1.set_title("Wasm Runtime Speed: Shiki WASI vs MoonBit Wasm-GC / Wasm")
    ax1.legend(loc="lower right", fontsize=8.3, frameon=True, facecolor="white")

    # Right: .wasm binary sizes (KiB)
    ax2.barh(y - h, [r[2] for r in rows], height=h, color=COLORS["shiki-wasi"], label="Shiki WASI p1 (.wasm)")
    ax2.barh(y, [r[4] for r in rows], height=h, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC (.wasm)")
    ax2.barh(y + h, [r[6] for r in rows], height=h, color=COLORS["moonbit-wasm"], label="MoonBit Wasm linear (.wasm)")
    ax2.scatter([14.0], [0], color=COLORS["shiki-wasmgc"], s=55, zorder=5, label="Shiki WasmGC (14 KiB)")

    for i, r in enumerate(rows):
        ax2.text(r[4] * 1.15, i, f"{r[4]:.1f} KiB", va="center", ha="left", fontsize=7.3, color="#86198f")

    ax2.set_xscale("log")
    ax2.set_xlim(4, 20000)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlabel(".wasm Binary Size (KiB, log scale, smaller is better)")
    ax2.set_title("Wasm Binary Size: Shiki vs MoonBit")
    ax2.legend(loc="lower right", fontsize=8.3, frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "06_wasm_shiki_vs_moonbit.png", dpi=160)
    plt.close(fig)


def chart_04_scaling_loglog() -> None:
    suites = [
        ("1brc", "1BRC (rows N) — Expected O(N)"),
        ("db-benchmark", "db-benchmark (rows N) — Expected O(N)"),
        ("pidigits", "CLBG pidigits (digits N) — Expected O(N^2)"),
        ("reverse_complement", "CLBG reverse_complement (N) — Expected O(N)"),
        ("k_nucleotide", "CLBG k_nucleotide (N) — Expected O(N log K)"),
        ("fasta", "CLBG fasta (N) — Expected O(N)"),
    ]
    impls = ["shiki-interp", "shiki-native", "shiki-wasi", "go", "python", "pypy"]
    markers = {"shiki-interp": "s", "shiki-native": "o", "shiki-wasi": "^", "go": "D", "python": "v", "pypy": "P"}

    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.2))
    for ax, (suite, title) in zip(axes.flat, suites):
        sdata = SCALING_DATA[suite]["impls"]
        all_ns = []
        all_ts = []
        for impl in impls:
            pts = [p for p in sdata[impl]["points"] if p.get("t") is not None and p["t"] > 0]
            if not pts:
                continue
            ns = [p["n"] for p in pts]
            ts = [p["t"] for p in pts]
            all_ns.extend(ns)
            all_ts.extend(ts)
            alpha = sdata[impl]["fit"]["alpha"]
            lw = 2.4 if impl.startswith("shiki") else 1.5
            ls = "-" if impl != "shiki-wasi" else "--"
            ax.loglog(ns, ts, marker=markers[impl], linewidth=lw, linestyle=ls, markersize=5.5,
                      color=COLORS[impl], label=f"{LABELS[impl]} (α={alpha:.2f})")

        # Add O(N) and O(N^2) visual slope guides anchored cleanly in the plot
        n_min, n_max = min(all_ns), max(all_ns)
        t_min, t_max = min(all_ts), max(all_ts)
        ref_x = np.array([n_min, n_max], dtype=float)
        anchor_t1 = t_min * 1.5
        ax.loglog(ref_x, anchor_t1 * (ref_x / n_min) ** 1.0, ":", color="#94a3b8", linewidth=1.2, label="ref O(N)")
        anchor_t2 = math.sqrt(t_min * t_max) * 0.15
        y2 = anchor_t2 * (ref_x / n_min) ** 2.0
        ax.loglog(ref_x, y2, "-.", color="#ef4444", alpha=0.5, linewidth=1.2, label="ref O(N^2)")

        ax.set_title(title, fontsize=10.5)
        ax.set_xlabel("Input size N (log scale)")
        ax.set_ylabel("Kernel time (s, log scale)")
        ax.set_ylim(t_min * 0.4, max(t_max * 2.5, 0.05))
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.legend(fontsize=7.2, loc="best", frameon=True, facecolor="white", framealpha=0.9)

    fig.suptitle("Empirical Scaling & Time Complexity Verification — Log-Log Plot T(N) vs N (Shiki v0.10.0 vs Go / CPython / PyPy)",
                 fontsize=13, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.975])
    fig.savefig(FIG_DIR / "04_scaling_loglog.png", dpi=160)
    plt.close(fig)


def chart_05_normalized_and_heatmap() -> None:
    fig = plt.figure(figsize=(15.0, 6.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0])

    # Left: T(N)/N normalized to smallest N for key O(N)-expected benchmarks (flat = O(N), rising = O(N^2))
    ax1 = fig.add_subplot(gs[0, 0])
    focus = [
        ("reverse_complement", "shiki-wasi", "reverse_comp: Shiki WASI p1 (O(N^2))", "#dc2626", "^", "-"),
        ("k_nucleotide", "shiki-wasi", "k_nucleotide: Shiki WASI p1 (O(N^2))", "#ea580c", "s", "-"),
        ("reverse_complement", "shiki-native", "reverse_comp: Shiki Native (O(N))", "#2563eb", "o", "-"),
        ("k_nucleotide", "shiki-native", "k_nucleotide: Shiki Native (O(N))", "#3b82f6", "D", "--"),
        ("db-benchmark", "shiki-native", "db-benchmark: Shiki Native (O(N))", "#10b981", "v", "-"),
        ("1brc", "shiki-native", "1brc: Shiki Native (O(N))", "#059669", "P", "--"),
        ("reverse_complement", "go", "reverse_comp: Go (O(N))", "#00add8", ".", ":"),
        ("k_nucleotide", "python", "k_nucleotide: CPython (O(N))", "#64748b", "x", ":"),
    ]
    for suite, impl, label, color, mk, ls in focus:
        pts = [p for p in SCALING_DATA[suite]["impls"][impl]["points"] if p.get("t") is not None and p["t"] > 0]
        n0 = pts[0]["n"]
        cost0 = pts[0]["t"] / n0
        xs = [p["n"] / n0 for p in pts]
        ys = [(p["t"] / p["n"]) / cost0 for p in pts]
        ax1.plot(xs, ys, marker=mk, linestyle=ls, linewidth=2.2, markersize=6, color=color, label=label)

    ax1.axhline(1.0, color="#475569", linestyle="--", linewidth=1.1, alpha=0.7)
    ax1.set_xlabel("Input Size Multiplier (N / N_min)")
    ax1.set_ylabel("Normalized Cost per Element: [T(N)/N] / [T(N_min)/N_min]")
    ax1.set_title("Per-Element Cost Growth: Flat = O(N), Linear Slope = O(N^2)")
    ax1.set_ylim(0, 27)
    ax1.set_xlim(0.5, 42)
    ax1.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white")

    # Right: Empirical exponent alpha heatmap (6 benchmarks x 6 implementations)
    ax2 = fig.add_subplot(gs[0, 1])
    suites = ["1brc", "db-benchmark", "fasta", "reverse_complement", "k_nucleotide", "pidigits"]
    suite_labels = ["1BRC\n(exp: 1.0)", "db-bench\n(exp: 1.0)", "fasta\n(exp: 1.0)",
                    "reverse_comp\n(exp: 1.0)", "k_nucleotide\n(exp: ~1.0)", "pidigits\n(exp: 2.0)"]
    impls = ["shiki-interp", "shiki-native", "shiki-wasi", "go", "python", "pypy"]
    impl_labels = ["Shiki\nInterp", "Shiki\nNative", "Shiki\nWASI p1", "Go\n1.24", "CPython\n3.12", "PyPy\n7.3"]

    mat = np.zeros((len(suites), len(impls)))
    for i, s in enumerate(suites):
        for j, im in enumerate(impls):
            mat[i, j] = SCALING_DATA[s]["impls"][im]["fit"]["alpha"]

    im_plot = ax2.imshow(mat, cmap="RdYlGn_r", vmin=0.7, vmax=2.3, aspect="auto")
    ax2.set_xticks(np.arange(len(impls)))
    ax2.set_xticklabels(impl_labels, fontsize=9)
    ax2.set_yticks(np.arange(len(suites)))
    ax2.set_yticklabels(suite_labels, fontsize=9)
    ax2.set_title("Empirical Complexity Exponent α (T(N) ∝ N^α)")
    ax2.grid(False)

    for i in range(len(suites)):
        for j in range(len(impls)):
            val = mat[i, j]
            txt_color = "white" if (val >= 1.9 or val <= 0.78) else "#0f172a"
            ax2.text(j, i, f"{val:.2f}", ha="center", va="center", color=txt_color, fontsize=9.5, fontweight="bold")

    cbar = fig.colorbar(im_plot, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Exponent α (1.0 ≈ O(N), 2.0 ≈ O(N^2))")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "05_scaling_normalized_and_alpha.png", dpi=160)
    plt.close(fig)


def main() -> None:
    chart_01_lang_comparison()
    chart_02_wasm_targets()
    chart_03_techempower()
    chart_04_scaling_loglog()
    chart_05_normalized_and_heatmap()
    chart_06_wasm_shiki_vs_moonbit()
    print("Generated 6 charts in:", FIG_DIR)
    for p in sorted(FIG_DIR.glob("*.png")):
        print(f"  {p.name} ({p.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
