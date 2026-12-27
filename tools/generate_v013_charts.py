#!/usr/bin/env python3
"""Generate publication-quality charts for the 2026-12-27 Shiki v0.13.0 benchmark report."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "reports" / "figures" / "2026-12-27"
FIG_DIR.mkdir(parents=True, exist_ok=True)

SCALING_V010 = json.loads(Path("/tmp/scaling_v010.json").read_text())
SCALING_V013 = json.loads(Path("/tmp/scaling_v013.json").read_text())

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
    "shiki-v010": "#93c5fd",       # light blue (v0.10.0)
    "shiki-wasi": "#f59e0b",       # amber
    "shiki-wasmgc": "#ec4899",     # pink
    "go": "#00add8",               # go cyan
    "moonbit-native": "#9333ea",   # purple
    "moonbit-wasm-gc": "#c026d3",  # fuchsia
    "moonbit-wasm": "#f43f5e",     # rose
    "node": "#65a30d",             # lime green
    "python": "#64748b",           # slate
    "pypy": "#10b981",             # emerald
}


def chart_01_v010_vs_v013_speedup() -> None:
    # Speedup factor of v0.13.0 over v0.10.0 (>1.0 = faster in v0.13.0)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.2), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Left: Native AOT & Interpreter speedups
    rows_nat = [
        ("pidigits (10k)", 15.253 / 4.110, 5.973 / 5.284),
        ("k_nucleotide", 1.956 / 0.772, 3.250 / 2.039),
        ("adbench", 0.091 / 0.049, 0.946 / 0.238),
        ("scimark (MFLOPS)", 266.52 / 148.26, 26.45 / 36.34),
        ("julia_micro", 0.798 / 0.466, 3.408 / 3.518),
        ("1brc (1M)", 3.171 / 2.022, 3.767 / 1.896),
        ("1brc (100k)", 0.315 / 0.207, 1.933 / 0.239),
        ("wasm_micro", 0.430 / 0.308, 2.508 / 2.726),
        ("db-bench (1M)", 3.677 / 2.861, 11.589 / 9.055),
        ("reverse_comp", 0.185 / 0.189, 1.533 / 0.323),
        ("fasta", 0.094 / 0.127, 1.409 / 0.260),
        ("regex_redux", 0.065 / 0.089, 1.365 / 0.153),
    ]
    names = [r[0] for r in rows_nat]
    y = np.arange(len(names))
    h = 0.36
    nat_sp = [r[1] for r in rows_nat]
    int_sp = [r[2] for r in rows_nat]

    b1 = ax1.barh(y - h / 2, nat_sp, height=h, color=COLORS["shiki-native"], label="Native AOT (v0.13 / v0.10)")
    b2 = ax1.barh(y + h / 2, int_sp, height=h, color=COLORS["shiki-interp"], label="Interpreter (v0.13 / v0.10)")
    ax1.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)
    for bar in b1:
        w = bar.get_width()
        ax1.text(w * 1.04, bar.get_y() + bar.get_height() / 2, f"{w:.2f}x", va="center", ha="left",
                 fontsize=7.8, fontweight="bold", color="#1e3a8a")
    for bar in b2:
        w = bar.get_width()
        ax1.text(w * 1.04, bar.get_y() + bar.get_height() / 2, f"{w:.2f}x", va="center", ha="left",
                 fontsize=7.5, color="#4338ca")

    ax1.set_xscale("log")
    ax1.set_xlim(0.5, 18.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Speedup Factor vs v0.10.0 (log scale, >1.0x = faster)")
    ax1.set_title("Native AOT & Interpreter Speedup (v0.10 -> v0.13)")
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")

    # Right: WASI p1 & TechEmpower Native AOT speedups
    rows_w = [
        ("reverse_comp (WASI p1)", 19.160 / 0.215, COLORS["shiki-wasi"], "89.1x (O(N^2)->O(N))"),
        ("pidigits N=500 (WASI p1)", 16.210 / 0.4469, COLORS["shiki-wasi"], "36.3x"),
        ("k_nucleotide N=2.5k (WASI)", 33.711 / 0.3602, COLORS["shiki-wasi"], "93.6x (O(N^2)->O(N))"),
        ("wasm_micro (WasmGC steady)", 0.420 / 0.212, COLORS["shiki-wasmgc"], "1.98x"),
        ("TechEmpower /db (Native)", 8356 / 4501, "#059669", "1.86x"),
        ("TechEmpower /fortunes (Nat)", 4163 / 2235, "#059669", "1.86x"),
        ("TechEmpower /json (Native)", 48380 / 35841, "#059669", "1.35x"),
        ("wasm_micro (WASI p1)", 0.430 / 0.321, COLORS["shiki-wasi"], "1.34x"),
        ("db-bench 1M (WASI p1)", 15.882 / 12.055, COLORS["shiki-wasi"], "1.32x"),
        ("TechEmpower /plaintext (Nat)", 49802 / 42610, "#059669", "1.17x"),
        ("1brc 1M (WASI p1)", 2.260 / 2.018, COLORS["shiki-wasi"], "1.12x"),
        ("fasta (WASI p1)", 0.164 / 0.146, COLORS["shiki-wasi"], "1.12x"),
    ]
    w_names = [r[0] for r in rows_w]
    w_vals = [r[1] for r in rows_w]
    w_cols = [r[2] for r in rows_w]
    w_lbls = [r[3] for r in rows_w]
    y2 = np.arange(len(w_names))

    ax2.barh(y2, w_vals, height=0.62, color=w_cols, edgecolor="white")
    ax2.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)
    for i, (val, lbl) in enumerate(zip(w_vals, w_lbls)):
        ax2.text(val * 1.08, i, lbl, va="center", ha="left", fontsize=8.0, fontweight="bold", color="#0f172a")

    ax2.set_xscale("log")
    ax2.set_xlim(0.7, 1100)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(w_names, fontsize=9)
    ax2.invert_yaxis()
    ax2.set_xlabel("Speedup Factor vs v0.10.0 (log scale, >1.0x = faster)")
    ax2.set_title("WASI / WasmGC & TechEmpower Speedup (v0.10 -> v0.13)")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "01_v010_vs_v013_speedup.png", dpi=160)
    plt.close(fig)


def chart_02_lang_comparison_v013() -> None:
    # (label, shiki_interp, shiki_native, go, mbt_native, node, cpython, pypy, higher_is_better)
    rows = [
        ("wasm_micro", 2.726, 0.308, 0.084, 0.095, 0.325, 3.819, 0.426, False),
        ("scimark (MFLOPS)", 26.45, 266.52, 1019.26, 865.66, 591.36, 19.35, 422.70, True),
        ("julia_micro", 3.518, 0.466, 0.166, 0.059, 0.381, 9.017, 0.500, False),
        ("adbench", 0.238, 0.049, 0.022, 0.015, 0.168, 0.313, 0.445, False),
        ("pidigits (10k)", 5.284, 4.110, 4.975, 5.570, 16.772, 9.327, 8.390, False),
        ("fasta", 0.260, 0.127, 0.014, 0.016, 0.120, 0.233, 0.141, False),
        ("reverse_comp", 0.323, 0.189, 0.018, 0.023, 0.155, 0.235, 0.164, False),
        ("k_nucleotide", 2.039, 0.772, 0.088, 0.130, 0.259, 0.525, 0.313, False),
        ("regex_redux", 0.153, 0.089, 0.294, 1.541, 0.124, 0.225, 0.232, False),
        ("db-bench (1M)", 9.055, 2.861, 0.947, 1.521, 1.612, 6.734, 2.604, False),
        ("1brc (100k)", 0.239, 0.207, 0.011, 0.017, 0.117, 0.146, 0.103, False),
        ("1brc (1M)", 1.896, 2.022, 0.068, 0.139, 0.442, 1.186, 0.376, False),
    ]

    names = [r[0] for r in rows]
    impl_keys = ["shiki-interp", "shiki-native", "go", "moonbit-native", "node", "pypy"]
    labels = {
        "shiki-interp": "Shiki 0.13 Interp",
        "shiki-native": "Shiki 0.13 Native",
        "go": "Go 1.24",
        "moonbit-native": "MoonBit Native",
        "node": "Node.js 24",
        "pypy": "PyPy 7.3",
    }
    speedups = {k: [] for k in impl_keys}
    for _, si, sn, go, mbt, nd, py, pp, hib in rows:
        vals = {"shiki-interp": si, "shiki-native": sn, "go": go, "moonbit-native": mbt, "node": nd, "pypy": pp}
        for k in impl_keys:
            speedups[k].append((vals[k] / py) if hib else (py / vals[k]))

    fig, ax = plt.subplots(figsize=(15.0, 6.4))
    x = np.arange(len(names))
    w = 0.135
    for idx, k in enumerate(impl_keys):
        offset = (idx - 2.5) * w
        bars = ax.bar(x + offset, speedups[k], width=w, label=labels[k], color=COLORS[k], edgecolor="white", linewidth=0.4)
        if k == "shiki-native":
            for b in bars:
                h = b.get_height()
                ax.annotate(f"{h:.1f}x", (b.get_x() + b.get_width() / 2, h),
                            xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                            fontsize=7.2, fontweight="bold", color="#1e3a8a")

    ax.axhline(1.0, color="#334155", linestyle="-", linewidth=1.3, label="CPython 3.12 baseline (1.0x)")
    ax.set_yscale("log")
    ax.set_ylim(0.08, 320)
    ax.set_ylabel("Speedup vs CPython 3.12 (log scale, higher is faster)")
    ax.set_title("Shiki v0.13.0 vs Go / MoonBit Native / Node.js 24 / CPython / PyPy (Best of 3 Runs)")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=25, ha="right")
    ax.legend(loc="upper right", ncol=4, fontsize=8.8, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "02_lang_comparison_v013.png", dpi=160)
    plt.close(fig)


def chart_03_wasm_v013_vs_moonbit() -> None:
    # (name, shiki_p1, p1_kb, shiki_gc_steady, gc_kb, mbt_gc, mbt_gc_kb, mbt_wasm, mbt_wasm_kb, higher_is_better)
    rows = [
        ("wasm_micro", 0.321, 60.7, 0.212, 13.8, 0.189, 6.7, 0.311, 8.6, False),
        ("scimark (MFLOPS)", 156.46, 220.1, 284.59, 53.8, 713.31, 18.3, 494.21, 20.4, True),
        ("julia_micro", 0.955, 138.2, 0.901, 32.8, 0.208, 9.6, 0.534, 12.8, False),
        ("adbench", 0.063, 702.7, 0.040, 158.8, 0.072, 35.9, 0.074, 43.6, False),
        ("pidigits (10k)", None, 493.9, 16.305, 17.8, 26.077, 14.0, 14.287, 20.6, False),
        ("fasta", 0.146, 81.1, 0.085, 22.6, 0.038, 8.8, 0.042, 11.2, False),
        ("reverse_comp", 0.215, 133.3, 0.145, 39.2, 0.059, 10.6, 0.071, 14.1, False),
        ("k_nucleotide", 4.395, 156.0, 1.819, 53.1, 0.241, 15.3, 0.228, 19.7, False),
        ("regex_redux", 0.280, 1129.1, 0.310, 36.2, 0.871, 189.6, 4.470, 167.2, False),
        ("db-bench (1M)", 12.055, 523.3, 8.269, 175.9, 2.092, 28.8, 3.473, 33.2, False),
        ("1brc (1M)", 2.018, 257.2, None, None, 13.069, 25.7, 0.530, 36.5, False),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.4), gridspec_kw={"width_ratios": [1.3, 1.0]})
    names = [r[0] for r in rows]
    y = np.arange(len(names))
    h = 0.20

    # Left: Speed normalized to MoonBit Wasm linear = 1.0x
    p1_rel, sgc_rel, mgc_rel, mw_rel = [], [], [], []
    for _, sp1, _, sgc, _, mgc, _, mw, _, hib in rows:
        mw_rel.append(1.0)
        mgc_rel.append((mgc / mw) if hib else (mw / mgc))
        p1_rel.append(((sp1 / mw) if hib else (mw / sp1)) if sp1 is not None else 0.0)
        sgc_rel.append(((sgc / mw) if hib else (mw / sgc)) if sgc is not None else 0.0)

    ax1.barh(y - 1.5 * h, p1_rel, height=h, color=COLORS["shiki-wasi"], label="Shiki 0.13 WASI p1 (Wasmtime)")
    ax1.barh(y - 0.5 * h, sgc_rel, height=h, color=COLORS["shiki-wasmgc"], label="Shiki 0.13 WasmGC steady (Node 24)")
    ax1.barh(y + 0.5 * h, mgc_rel, height=h, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC (moonrun)")
    ax1.barh(y + 1.5 * h, mw_rel, height=h, color=COLORS["moonbit-wasm"], label="MoonBit Wasm linear (1.0x ref)")
    ax1.axvline(1.0, color="#475569", linestyle="--", linewidth=1.2)

    ax1.text(0.025, 4 - 1.5 * h, "TIMEOUT (>60s)", va="center", ha="left", fontsize=7.2, color="#b91c1c", fontweight="bold")
    ax1.text(0.025, 10 - 0.5 * h, "N/A (Fs)", va="center", ha="left", fontsize=7.2, color="#64748b")

    ax1.set_xscale("log")
    ax1.set_xlim(0.02, 25.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Relative Speed vs MoonBit Wasm linear (log scale, higher is faster)")
    ax1.set_title("Wasm Runtime Speed: Shiki v0.13 vs MoonBit")
    ax1.legend(loc="lower right", fontsize=8.0, frameon=True, facecolor="white")

    # Right: .wasm binary size (KiB)
    ax2.barh(y - 1.0 * h, [r[2] for r in rows], height=h * 1.1, color=COLORS["shiki-wasi"], label="Shiki 0.13 WASI p1")
    ax2.barh(y, [r[4] if r[4] is not None else 0 for r in rows], height=h * 1.1, color=COLORS["shiki-wasmgc"], label="Shiki 0.13 WasmGC")
    ax2.barh(y + 1.0 * h, [r[6] for r in rows], height=h * 1.1, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC")

    for i, r in enumerate(rows):
        if r[4] is not None:
            ax2.text(r[4] * 1.12, i, f"{r[4]:.1f} KiB", va="center", ha="left", fontsize=7.2, color="#be185d", fontweight="bold")

    ax2.set_xscale("log")
    ax2.set_xlim(4, 3000)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlabel(".wasm Binary Size (KiB, log scale, smaller is better)")
    ax2.set_title("Wasm Binary Size: Shiki v0.13 vs MoonBit")
    ax2.legend(loc="lower right", fontsize=8.0, frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "03_wasm_v013_vs_moonbit.png", dpi=160)
    plt.close(fig)


def chart_04_techempower_v013() -> None:
    endpoints = ["/plaintext", "/json", "/db", "/fortunes"]
    data = {
        "shiki-v010": [42610, 35841, 4501, 2235],
        "shiki-native": [49802, 48380, 8356, 4163],
        "shiki-interp": [21099, 19862, 5918, 3734],
        "go": [59558, 58903, 23023, 10450],
        "node": [16223, 15651, 8506, 5802],
        "python": [4687, 4052, 2113, 666],
        "pypy": [8139, 9730, 6354, 2064],
    }
    labels = {
        "shiki-v010": "Shiki 0.10 Native",
        "shiki-native": "Shiki 0.13 Native",
        "shiki-interp": "Shiki 0.13 Interp",
        "go": "Go 1.24",
        "node": "Node.js 24",
        "python": "CPython 3.12",
        "pypy": "PyPy 7.3",
    }

    fig, ax = plt.subplots(figsize=(13.5, 5.6))
    x = np.arange(len(endpoints))
    keys = ["shiki-v010", "shiki-native", "shiki-interp", "go", "node", "python", "pypy"]
    w = 0.118
    for idx, k in enumerate(keys):
        offset = (idx - 3.0) * w
        bars = ax.bar(x + offset, data[k], width=w, label=labels[k], color=COLORS[k], edgecolor="white")
        for b in bars:
            h = b.get_height()
            lbl = f"{h/1000:.1f}k" if h >= 1000 else f"{h}"
            ax.annotate(lbl, (b.get_x() + b.get_width() / 2, h),
                        xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                        fontsize=6.8, fontweight="bold" if k == "shiki-native" else "normal")

    ax.set_ylabel("Throughput (req/s, higher is better)")
    ax.set_title("TechEmpower Web Benchmark (wrk -t4 -c32 -d5s) — Shiki v0.10.0 vs v0.13.0 & Other Languages")
    ax.set_xticks(x)
    ax.set_xticklabels(endpoints, fontsize=11, fontweight="bold")
    ax.set_ylim(0, 68000)
    ax.legend(loc="upper right", ncol=4, fontsize=8.8, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "04_techempower_v013.png", dpi=160)
    plt.close(fig)


def chart_05_scaling_v010_vs_v013() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0))
    panels = [
        ("reverse_complement", "reverse_complement (Expected O(N))"),
        ("k_nucleotide", "k_nucleotide (Expected O(N log K))"),
        ("pidigits", "pidigits (Expected O(N^2))"),
    ]
    for ax, (suite, title) in zip(axes, panels):
        series = [
            (SCALING_V010[suite]["impls"]["shiki-wasi"], "v0.10 WASI p1", "#dc2626", "^", "--"),
            (SCALING_V013[suite]["impls"]["shiki-wasi"], "v0.13 WASI p1", "#f59e0b", "o", "-"),
            (SCALING_V010[suite]["impls"]["shiki-native"], "v0.10 Native", "#93c5fd", "s", "--"),
            (SCALING_V013[suite]["impls"]["shiki-native"], "v0.13 Native", "#2563eb", "D", "-"),
        ]
        for data, lbl, col, mk, ls in series:
            pts = [p for p in data["points"] if p.get("t") is not None and p["t"] > 0]
            if not pts:
                continue
            ns = [p["n"] for p in pts]
            ts = [p["t"] for p in pts]
            alpha = data["fit"]["alpha"]
            ax.loglog(ns, ts, marker=mk, linestyle=ls, linewidth=2.2, markersize=6, color=col,
                      label=f"{lbl} (α={alpha:.2f})")
        ax.set_title(title, fontsize=10.5)
        ax.set_xlabel("Input size N (log scale)")
        ax.set_ylabel("Kernel time (s, log scale)")
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.legend(loc="best", fontsize=8.0, frameon=True, facecolor="white")

    fig.suptitle("Complexity Fix Verification: Shiki v0.10.0 (O(N^2) on WASI) -> v0.13.0 (O(N) / True O(N^2))",
                 fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(FIG_DIR / "05_scaling_v010_vs_v013.png", dpi=160)
    plt.close(fig)


def main() -> None:
    chart_01_v010_vs_v013_speedup()
    chart_02_lang_comparison_v013()
    chart_03_wasm_v013_vs_moonbit()
    chart_04_techempower_v013()
    chart_05_scaling_v010_vs_v013()
    print("Generated 5 v0.13.0 charts in:", FIG_DIR)
    for p in sorted(FIG_DIR.glob("*.png")):
        print(f"  {p.name} ({p.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
