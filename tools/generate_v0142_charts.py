#!/usr/bin/env python3
"""Generate publication-quality charts for the 2026-12-31 Shiki v0.14.2 benchmark report."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "reports" / "figures" / "2026-12-31-v0.14.2"
FIG_DIR.mkdir(parents=True, exist_ok=True)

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
    "shiki-v010": "#dbeafe",       # very pale blue (v0.10.0)
    "shiki-v013": "#93c5fd",       # light blue (v0.13.0)
    "shiki-v0140": "#60a5fa",      # medium blue (v0.14.0)
    "shiki-v0141": "#2563eb",      # bright blue (v0.14.1)
    "shiki-native": "#1e3a8a",     # deep royal navy (v0.14.2)
    "shiki-interp": "#6366f1",     # indigo
    "shiki-wasi": "#f59e0b",       # amber
    "shiki-wasmgc-v13": "#fbcfe8", # pale pink
    "shiki-wasmgc-v14": "#f472b6", # medium pink
    "shiki-wasmgc-v141": "#ec4899",# bright pink
    "shiki-wasmgc": "#9d174d",     # deep magenta (v0.14.2)
    "techempower": "#059669",      # emerald
    "prove": "#0d9488",            # teal
    "go": "#00add8",               # go cyan
    "moonbit-native": "#9333ea",   # purple
    "moonbit-wasm-gc": "#c026d3",  # fuchsia
    "moonbit-wasm": "#f43f5e",     # rose
    "node": "#65a30d",             # lime green
    "python": "#64748b",           # slate
    "pypy": "#10b981",             # emerald
}


def chart_01_v0141_vs_v0142_speedup() -> None:
    """Direct v0.14.1 -> v0.14.2 speedup across Native, Interpreter, WasmGC, WASI, Stage 2 prove."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.2, 6.4), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Left: Native AOT & Interpreter speedups (v0.14.2 vs v0.14.1)
    rows_nat = [
        ("reverse_comp", 0.107 / 0.109, 36.315 / 0.317),
        ("1brc (100k)", 0.143 / 0.138, 0.515 / 0.223),
        ("1brc (1M)", 1.396 / 1.364, 4.295 / 1.937),
        ("fasta", 0.051 / 0.054, 0.299 / 0.237),
        ("regex_redux", 0.042 / 0.042, 0.188 / 0.151),
        ("wasm_micro", 0.191 / 0.182, 1.661 / 1.842),
        ("pidigits (10k)", 3.966 / 3.859, 4.676 / 5.154),
        ("julia_micro", 0.348 / 0.346, 2.694 / 2.843),
        ("adbench", 0.049 / 0.050, 0.176 / 0.192),
        ("scimark (MFLOPS)", 332.67 / 342.94, 36.30 / 39.42),
        ("k_nucleotide", 0.672 / 0.728, 1.986 / 1.993),
        ("db-bench (1M)", 2.799 / 3.103, 8.279 / 8.567),
    ]
    names = [r[0] for r in rows_nat]
    y = np.arange(len(names))
    h = 0.36
    nat_sp = [r[1] for r in rows_nat]
    int_sp = [r[2] for r in rows_nat]

    b1 = ax1.barh(y - h / 2, nat_sp, height=h, color=COLORS["shiki-native"], label="Native AOT (v0.14.2 / v0.14.1)")
    b2 = ax1.barh(y + h / 2, [min(v, 3.2) for v in int_sp], height=h, color=COLORS["shiki-interp"], label="Interpreter Stage 0 (v0.14.2 / v0.14.1)")
    ax1.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)
    for bar, v in zip(b1, nat_sp):
        ax1.text(v * 1.03, bar.get_y() + bar.get_height() / 2, f"{v:.2f}x", va="center", ha="left",
                 fontsize=7.6, fontweight="bold", color="#1e3a8a")
    for bar, v in zip(b2, int_sp):
        if v > 10.0:
            ax1.text(3.2 * 1.03, bar.get_y() + bar.get_height() / 2, f"{v:.1f}x (#1065 fixed!)", va="center", ha="left",
                     fontsize=7.4, fontweight="bold", color="#047857")
        elif v > 2.0:
            ax1.text(v * 1.03, bar.get_y() + bar.get_height() / 2, f"{v:.2f}x (#1066 fixed!)", va="center", ha="left",
                     fontsize=7.4, fontweight="bold", color="#047857")
        else:
            ax1.text(v * 1.03, bar.get_y() + bar.get_height() / 2, f"{v:.2f}x", va="center", ha="left",
                     fontsize=7.4, color="#4338ca")

    ax1.set_xscale("log")
    ax1.set_xlim(0.75, 7.2)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Speedup Factor vs v0.14.1 (log scale, >1.0x = faster)")
    ax1.set_title("Native AOT & Interpreter (v0.14.1 -> v0.14.2)")
    ax1.legend(loc="lower right", fontsize=8.0, frameon=True, facecolor="white")

    # Right: Stage 2 prove, WasmGC, WASI & TechEmpower highlights
    rows_w = [
        ("VerifyThis max_element (Stage 2)", 3.034 / 0.373, COLORS["prove"], "8.13x (3.03s -> 0.37s)"),
        ("VerifyThis insertion_sort (Stage 2)", 2.997 / 0.384, COLORS["prove"], "7.80x (3.00s -> 0.38s)"),
        ("VerifyThis binary_search (Stage 2)", 3.120 / 0.539, COLORS["prove"], "5.79x (3.12s -> 0.54s)"),
        ("TechEmpower /json (shiki run)", 50554 / 17258, COLORS["techempower"], "2.93x (50.6k req/s)"),
        ("TechEmpower /plaintext (shiki run)", 44449 / 21299, COLORS["techempower"], "2.09x (44.4k req/s)"),
        ("TechEmpower /fortunes (Native vs .0)", 5859 / 4472, COLORS["techempower"], "1.31x (5.9k, #1064 fixed!)"),
        ("wasm_micro (WASI p2)", 0.232 / 0.197, COLORS["shiki-wasi"], "1.18x (0.232s -> 0.197s)"),
        ("adbench (WASI p2)", 0.066 / 0.056, COLORS["shiki-wasi"], "1.18x (0.066s -> 0.056s)"),
        ("db-bench 1M (WASI p2)", 12.651 / 10.795, COLORS["shiki-wasi"], "1.17x (12.65s -> 10.80s)"),
        ("scimark (WASI p1)", 222.32 / 193.28, COLORS["shiki-wasi"], "1.15x (222.3 MFLOPS)"),
        ("wasm_micro (WasmGC steady)", 0.153 / 0.134, COLORS["shiki-wasmgc"], "1.14x (0.153s -> 0.134s)"),
        ("scimark (WasmGC steady)", 425.89 / 378.66, COLORS["shiki-wasmgc"], "1.12x (425.9 MFLOPS, >PyPy)"),
    ]
    w_names = [r[0] for r in rows_w]
    w_vals = [r[1] for r in rows_w]
    w_cols = [r[2] for r in rows_w]
    w_lbls = [r[3] for r in rows_w]
    y2 = np.arange(len(w_names))

    ax2.barh(y2, w_vals, height=0.62, color=w_cols, edgecolor="white")
    ax2.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)
    for i, (val, lbl) in enumerate(zip(w_vals, w_lbls)):
        ax2.text(val * 1.05, i, lbl, va="center", ha="left", fontsize=7.6, fontweight="bold", color="#0f172a")

    ax2.set_xscale("log")
    ax2.set_xlim(0.85, 32.0)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(w_names, fontsize=8.4)
    ax2.invert_yaxis()
    ax2.set_xlabel("Speedup Factor vs v0.14.1 (log scale, >1.0x = faster)")
    ax2.set_title("Stage 2 Prove, WasmGC / WASI & TechEmpower Highlights")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "01_v0141_vs_v0142_speedup.png", dpi=160)
    plt.close(fig)


def chart_02_version_progression() -> None:
    """Two-panel release progression: Left = Native AOT (v0.10 -> v0.14.2), Right = WasmGC (v0.13 -> v0.14.2)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.2, 5.9), gridspec_kw={"width_ratios": [1.32, 1.0]})

    # Left: Native AOT vs v0.10.0 = 1.0x
    rows_nat = [
        ("pidigits (10k)", 15.253, 4.110, 3.892, 3.966, 3.859, False),
        ("k_nucleotide", 1.956, 0.772, 1.027, 0.672, 0.728, False),
        ("wasm_micro", 0.430, 0.308, 0.185, 0.191, 0.182, False),
        ("1brc (1M)", 3.171, 2.022, 1.387, 1.396, 1.364, False),
        ("julia_micro", 0.798, 0.466, 0.428, 0.348, 0.346, False),
        ("scimark", 148.26, 266.52, 326.24, 342.94, 332.67, True),
        ("adbench", 0.091, 0.049, 0.051, 0.049, 0.050, False),
        ("fasta", 0.094, 0.127, 0.129, 0.051, 0.054, False),
        ("reverse_comp", 0.185, 0.189, 0.193, 0.107, 0.109, False),
        ("regex_redux", 0.065, 0.089, 0.083, 0.042, 0.042, False),
    ]
    n1 = [r[0] for r in rows_nat]
    x1 = np.arange(len(n1))
    w1 = 0.165
    v10 = [1.0 for _ in rows_nat]
    v13 = [(r[2] / r[1]) if r[6] else (r[1] / r[2]) for r in rows_nat]
    v140 = [(r[3] / r[1]) if r[6] else (r[1] / r[3]) for r in rows_nat]
    v141 = [(r[4] / r[1]) if r[6] else (r[1] / r[4]) for r in rows_nat]
    v142 = [(r[5] / r[1]) if r[6] else (r[1] / r[5]) for r in rows_nat]

    ax1.bar(x1 - 2.0 * w1, v10, width=w1, color=COLORS["shiki-v010"], edgecolor="white", label="v0.10.0 (1.0x)")
    ax1.bar(x1 - 1.0 * w1, v13, width=w1, color=COLORS["shiki-v013"], edgecolor="white", label="v0.13.0")
    ax1.bar(x1 + 0.0 * w1, v140, width=w1, color=COLORS["shiki-v0140"], edgecolor="white", label="v0.14.0")
    ax1.bar(x1 + 1.0 * w1, v141, width=w1, color=COLORS["shiki-v0141"], edgecolor="white", label="v0.14.1")
    b142 = ax1.bar(x1 + 2.0 * w1, v142, width=w1, color=COLORS["shiki-native"], edgecolor="white", label="v0.14.2")
    for b in b142:
        h = b.get_height()
        ax1.annotate(f"{h:.2f}x", (b.get_x() + b.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                     fontsize=7.2, fontweight="bold", color="#1e3a8a")
    ax1.axhline(1.0, color="#334155", linestyle="--", linewidth=1.0)
    ax1.set_ylim(0, 4.55)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(n1, rotation=24, ha="right")
    ax1.set_ylabel("Cumulative Speedup vs v0.10.0 (higher is faster)")
    ax1.set_title("Native AOT Progression (v0.10 -> v0.13 -> v0.14.0 -> v0.14.1 -> v0.14.2)")
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white")

    # Right: WasmGC steady vs v0.13.0 = 1.0x
    rows_gc = [
        ("fasta", 0.085, 0.071, 0.024, 0.023, False),
        ("julia_micro", 0.901, 0.277, 0.266, 0.261, False),
        ("db-bench 1M", 8.269, 2.990, 2.866, 2.997, False),
        ("reverse_comp", 0.145, 0.110, 0.057, 0.059, False),
        ("adbench", 0.040, 0.022, 0.020, 0.021, False),
        ("wasm_micro", 0.212, 0.159, 0.153, 0.134, False),
        ("scimark", 284.59, 373.02, 378.66, 425.89, True),
        ("regex_redux", 0.310, 0.283, 0.253, 0.241, False),
    ]
    n2 = [r[0] for r in rows_gc]
    x2 = np.arange(len(n2))
    w2 = 0.20
    g13 = [1.0 for _ in rows_gc]
    g140 = [(r[2] / r[1]) if r[5] else (r[1] / r[2]) for r in rows_gc]
    g141 = [(r[3] / r[1]) if r[5] else (r[1] / r[3]) for r in rows_gc]
    g142 = [(r[4] / r[1]) if r[5] else (r[1] / r[4]) for r in rows_gc]

    ax2.bar(x2 - 1.5 * w2, g13, width=w2, color=COLORS["shiki-wasmgc-v13"], edgecolor="white", label="v0.13.0 (1.0x)")
    ax2.bar(x2 - 0.5 * w2, g140, width=w2, color=COLORS["shiki-wasmgc-v14"], edgecolor="white", label="v0.14.0")
    ax2.bar(x2 + 0.5 * w2, g141, width=w2, color=COLORS["shiki-wasmgc-v141"], edgecolor="white", label="v0.14.1")
    bg142 = ax2.bar(x2 + 1.5 * w2, g142, width=w2, color=COLORS["shiki-wasmgc"], edgecolor="white", label="v0.14.2")
    for b in bg142:
        h = b.get_height()
        ax2.annotate(f"{h:.2f}x", (b.get_x() + b.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                     fontsize=7.3, fontweight="bold", color="#9d174d")
    ax2.axhline(1.0, color="#334155", linestyle="--", linewidth=1.0)
    ax2.set_ylim(0, 4.30)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(n2, rotation=24, ha="right")
    ax2.set_ylabel("Speedup vs v0.13.0 WasmGC steady (higher is faster)")
    ax2.set_title("WasmGC Steady Progression (v0.13 -> v0.14.0 -> v0.14.1 -> v0.14.2)")
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "02_version_progression.png", dpi=160)
    plt.close(fig)


def chart_03_lang_comparison_v0142() -> None:
    """Cross-language comparison vs CPython 3.12 = 1.0x baseline."""
    # (label, shiki_interp, shiki_native, go, mbt_native, node, cpython, pypy, higher_is_better)
    rows = [
        ("wasm_micro", 1.842, 0.182, 0.084, 0.095, 0.325, 3.819, 0.426, False),
        ("scimark (MFLOPS)", 36.30, 332.67, 1019.26, 865.66, 591.36, 19.35, 422.70, True),
        ("julia_micro", 2.843, 0.346, 0.166, 0.059, 0.381, 9.017, 0.500, False),
        ("adbench", 0.192, 0.050, 0.022, 0.015, 0.168, 0.313, 0.445, False),
        ("pidigits (10k)", 5.154, 3.859, 4.975, 5.570, 16.772, 9.327, 8.390, False),
        ("fasta", 0.237, 0.054, 0.014, 0.016, 0.120, 0.233, 0.141, False),
        ("reverse_comp", 0.317, 0.109, 0.018, 0.023, 0.155, 0.235, 0.164, False),
        ("k_nucleotide", 1.993, 0.728, 0.088, 0.130, 0.259, 0.525, 0.313, False),
        ("regex_redux", 0.151, 0.042, 0.294, 1.541, 0.124, 0.225, 0.232, False),
        ("db-bench (1M)", 8.567, 3.103, 0.947, 1.521, 1.612, 6.734, 2.604, False),
        ("1brc (100k)", 0.223, 0.138, 0.011, 0.017, 0.117, 0.146, 0.103, False),
        ("1brc (1M)", 1.937, 1.364, 0.068, 0.139, 0.442, 1.186, 0.376, False),
    ]

    names = [r[0] for r in rows]
    impl_keys = ["shiki-interp", "shiki-native", "go", "moonbit-native", "node", "pypy"]
    labels = {
        "shiki-interp": "Shiki 0.14.2 Interp",
        "shiki-native": "Shiki 0.14.2 Native",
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
                            fontsize=7.3, fontweight="bold", color="#1e3a8a")

    ax.axhline(1.0, color="#334155", linestyle="-", linewidth=1.3, label="CPython 3.12 baseline (1.0x)")
    ax.set_yscale("log")
    ax.set_ylim(0.10, 340)
    ax.set_ylabel("Speedup vs CPython 3.12 (log scale, higher is faster)")
    ax.set_title("Shiki v0.14.2 vs Go / MoonBit Native / Node.js 24 / CPython / PyPy (Best of 3 Runs)")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=25, ha="right")
    ax.legend(loc="upper right", ncol=4, fontsize=8.8, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "03_lang_comparison_v0142.png", dpi=160)
    plt.close(fig)


def chart_04_wasm_v0142_vs_moonbit() -> None:
    """Wasm runtime speed & binary size: Shiki v0.14.2 (WASI p1 & WasmGC) vs MoonBit."""
    # (name, shiki_p1, p1_kb, shiki_gc_steady, gc_kb, mbt_gc, mbt_gc_kb, mbt_wasm, mbt_wasm_kb, higher_is_better)
    rows = [
        ("wasm_micro", 0.204, 51.6, 0.134, 13.7, 0.189, 6.7, 0.311, 8.6, False),
        ("scimark (MFLOPS)", 222.32, 162.6, 425.89, 45.8, 713.31, 18.3, 494.21, 20.4, True),
        ("julia_micro", 0.513, 117.1, 0.261, 31.2, 0.208, 9.6, 0.534, 12.8, False),
        ("adbench", 0.058, 571.6, 0.021, 141.0, 0.072, 35.9, 0.074, 43.6, False),
        ("pidigits (10k)", None, 505.9, 15.624, 18.3, 26.077, 14.0, 14.287, 20.6, False),
        ("fasta", 0.056, 69.4, 0.023, 20.9, 0.038, 8.8, 0.042, 11.2, False),
        ("reverse_comp", 0.106, 119.4, 0.059, 38.1, 0.059, 10.6, 0.071, 14.1, False),
        ("k_nucleotide", 4.528, 143.3, 1.686, 52.2, 0.241, 15.3, 0.228, 19.7, False),
        ("regex_redux", 0.219, 1132.0, 0.241, 38.2, 0.871, 189.6, 4.470, 167.2, False),
        ("db-bench (1M)", 10.912, 504.3, 2.997, 178.3, 2.092, 28.8, 3.473, 33.2, False),
        ("1brc (1M)", 1.904, 254.6, None, None, 13.069, 25.7, 0.530, 36.5, False),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.4), gridspec_kw={"width_ratios": [1.3, 1.0]})
    names = [r[0] for r in rows]
    y = np.arange(len(names))
    h = 0.20

    p1_rel, sgc_rel, mgc_rel, mw_rel = [], [], [], []
    for _, sp1, _, sgc, _, mgc, _, mw, _, hib in rows:
        mw_rel.append(1.0)
        mgc_rel.append((mgc / mw) if hib else (mw / mgc))
        p1_rel.append(((sp1 / mw) if hib else (mw / sp1)) if sp1 is not None else 0.0)
        sgc_rel.append(((sgc / mw) if hib else (mw / sgc)) if sgc is not None else 0.0)

    ax1.barh(y - 1.5 * h, p1_rel, height=h, color=COLORS["shiki-wasi"], label="Shiki 0.14.2 WASI p1 (Wasmtime)")
    ax1.barh(y - 0.5 * h, sgc_rel, height=h, color=COLORS["shiki-wasmgc"], label="Shiki 0.14.2 WasmGC steady (Node 24)")
    ax1.barh(y + 0.5 * h, mgc_rel, height=h, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC (moonrun)")
    ax1.barh(y + 1.5 * h, mw_rel, height=h, color=COLORS["moonbit-wasm"], label="MoonBit Wasm linear (1.0x ref)")
    ax1.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)

    ax1.text(0.025, 4 - 1.5 * h, "TIMEOUT (>60s)", va="center", ha="left", fontsize=7.5, color="#b91c1c", fontweight="bold")
    ax1.text(0.025, 10 - 0.5 * h, "N/A (Fs)", va="center", ha="left", fontsize=7.5, color="#64748b")

    ax1.set_xscale("log")
    ax1.set_xlim(0.02, 32)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Relative Speed vs MoonBit Wasm linear (log scale, higher is faster)")
    ax1.set_title("Wasm Runtime Speed: Shiki v0.14.2 vs MoonBit")
    ax1.legend(loc="lower right", fontsize=8.1, frameon=True, facecolor="white")

    # Right: Binary sizes (KiB)
    p1_kb = [r[2] for r in rows]
    sgc_kb = [r[4] if r[4] is not None else 0.0 for r in rows]
    mgc_kb = [r[6] for r in rows]
    h2 = 0.26
    ax2.barh(y - h2, p1_kb, height=h2, color=COLORS["shiki-wasi"], label="Shiki 0.14.2 WASI p1")
    ax2.barh(y, sgc_kb, height=h2, color=COLORS["shiki-wasmgc"], label="Shiki 0.14.2 WasmGC")
    ax2.barh(y + h2, mgc_kb, height=h2, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC")
    for i, val in enumerate(sgc_kb):
        if val > 0:
            ax2.text(val * 1.12, i, f"{val:.1f} KiB", va="center", ha="left", fontsize=7.3, color="#9d174d", fontweight="bold")
    ax2.set_xscale("log")
    ax2.set_xlim(4, 3000)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlabel(".wasm Binary Size (KiB, log scale, smaller is better)")
    ax2.set_title("Wasm Binary Size: Shiki v0.14.2 vs MoonBit")
    ax2.legend(loc="lower right", fontsize=8.1, frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "04_wasm_v0142_vs_moonbit.png", dpi=160)
    plt.close(fig)


def chart_05_techempower_v0142() -> None:
    """TechEmpower Web Benchmark progression (v0.13 -> v0.14.2) vs Reference Servers."""
    endpoints = ["/plaintext", "/json", "/db", "/fortunes"]
    data = {
        "Shiki 0.14.0 Native": [56518, 46663, 9847, 4472],
        "Shiki 0.14.1 Native": [51700, 52245, 0, 0],
        "Shiki 0.14.2 Native": [57500, 49800, 9599, 5859],
        "Shiki 0.14.2 shiki run": [44449, 50554, 9527, 5677],
        "Go 1.24": [59558, 58903, 23023, 10450],
        "Node.js 24": [16223, 15651, 8506, 5802],
        "PyPy 7.3": [8139, 9730, 6354, 2064],
        "CPython 3.12": [4687, 4052, 2113, 666],
    }
    cols = {
        "Shiki 0.14.0 Native": COLORS["shiki-v0140"],
        "Shiki 0.14.1 Native": COLORS["shiki-v0141"],
        "Shiki 0.14.2 Native": COLORS["shiki-native"],
        "Shiki 0.14.2 shiki run": COLORS["shiki-interp"],
        "Go 1.24": COLORS["go"],
        "Node.js 24": COLORS["node"],
        "PyPy 7.3": COLORS["pypy"],
        "CPython 3.12": COLORS["python"],
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.2, 5.5), gridspec_kw={"width_ratios": [1.0, 1.0]})

    for ax, idxs, title in [
        (ax1, [0, 1], "HTTP Throughput (/plaintext & /json)"),
        (ax2, [2, 3], "SQLite + Template Throughput (/db & /fortunes)"),
    ]:
        keys = list(data.keys())
        x = np.arange(len(idxs))
        w = 0.10
        for j, k in enumerate(keys):
            vals = [data[k][i] for i in idxs]
            offset = (j - (len(keys) - 1) / 2) * w
            bars = ax.bar(x + offset, vals, width=w, color=cols[k], label=k, edgecolor="white", linewidth=0.4)
            if k == "Shiki 0.14.2 Native":
                for b in bars:
                    h = b.get_height()
                    ax.annotate(f"{h:,.0f}", (b.get_x() + b.get_width() / 2, h),
                                xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                                fontsize=8.0, fontweight="bold", color="#1e3a8a")
            elif k == "Shiki 0.14.1 Native":
                for b in bars:
                    if b.get_height() == 0:
                        ax.annotate("SIGSEGV (.1)", (b.get_x() + b.get_width() / 2, 400),
                                    ha="center", va="bottom", rotation=90, fontsize=7.0, fontweight="bold", color="#b91c1c")
        ax.set_xticks(x)
        ax.set_xticklabels([endpoints[i] for i in idxs], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Requests / sec (wrk -t4 -c32 -d5s)")
        ax.set_title(title)
        ax.set_ylim(0, max(data["Go 1.24"][i] for i in idxs) * 1.18)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, fontsize=8.8, frameon=True, facecolor="white", bbox_to_anchor=(0.5, 0.995))
    fig.suptitle("TechEmpower Web Benchmark: Shiki v0.14.0 -> v0.14.1 -> v0.14.2 vs Reference Servers", y=1.04, fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(FIG_DIR / "05_techempower_v0142.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    chart_01_v0141_vs_v0142_speedup()
    chart_02_version_progression()
    chart_03_lang_comparison_v0142()
    chart_04_wasm_v0142_vs_moonbit()
    chart_05_techempower_v0142()
    print(f"Generated 5 charts in {FIG_DIR}")


if __name__ == "__main__":
    main()
