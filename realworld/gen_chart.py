#!/usr/bin/env python3
"""Generate publication-grade 4-panel SVG chart for the Real-World 4-Language Benchmark."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "reports" / "data" / "2027-01-02-realworld-4lang.json"
OUT_SVG = ROOT / "reports" / "figures" / "2027-01-02-realworld-4lang" / "01_realworld_4lang.svg"
OUT_SVG.parent.mkdir(parents=True, exist_ok=True)

data = json.loads(DATA_PATH.read_text())
rt = data["runtime"]
bld = data["builds"]

COLORS = {
    "shiki": "#6366F1",  # indigo
    "rust": "#F97316",   # orange
    "go": "#06B6D4",     # cyan
    "node": "#22C55E",   # green
}
LABELS = {
    "shiki": "Shiki v0.15.2 (Native)",
    "rust": "Rust 1.100 (-O3)",
    "go": "Go 1.24.3",
    "node": "Node.js v22.23",
}
ORDER = ["shiki", "rust", "go", "node"]


def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def hbar_group(
    x: float,
    y: float,
    w: float,
    title: str,
    subtitle: str,
    groups: list[tuple[str, dict[str, tuple[float, str]]]],
    unit: str = "ms",
    max_val_override: float | None = None,
) -> list[str]:
    out = []
    if title:
        out.append(f'<text x="{x}" y="{y}" class="panel-title">{esc(title)}</text>')
        out.append(f'<text x="{x}" y="{y + 17}" class="panel-sub">{esc(subtitle)}</text>')
        cur_y = y + 34
    else:
        cur_y = y
    label_w = 132
    bar_x = x + label_w
    bar_max_w = w - label_w - 175

    all_vals = [v[0] for _, d in groups for v in d.values()]
    vmax = max_val_override if max_val_override else max(all_vals) * 1.08

    for g_label, lang_map in groups:
        out.append(f'<text x="{x}" y="{cur_y + 11}" class="group-label">{esc(g_label)}</text>')
        for lang in ORDER:
            if lang not in lang_map:
                continue
            val, badge = lang_map[lang]
            bw = max(2.0, (val / vmax) * bar_max_w)
            col = COLORS[lang]
            weight = 'font-weight="700"' if lang == "shiki" else ""
            out.append(
                f'<rect x="{bar_x:.1f}" y="{cur_y:.1f}" width="{bw:.1f}" height="13" rx="3" fill="{col}"/>'
            )
            out.append(
                f'<text x="{bar_x - 6:.1f}" y="{cur_y + 10.5:.1f}" text-anchor="end" class="lang-tag" {weight}>{lang.upper() if lang != "node" else "NODE"}</text>'
            )
            txt = f"{val:.1f} {unit}" if val >= 10 else f"{val:.2f} {unit}"
            if badge:
                txt += f"  ({badge})"
            out.append(
                f'<text x="{bar_x + bw + 6:.1f}" y="{cur_y + 10.5:.1f}" class="val-label" {weight}>{esc(txt)}</text>'
            )
            cur_y += 17
        cur_y += 11
    return out


W, H = 1220, 860
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
    """<style>
    text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans JP", sans-serif; fill: #0F172A; }
    .bg { fill: #FFFFFF; }
    .card { fill: #F8FAFC; stroke: #E2E8F0; stroke-width: 1.2; }
    .title { font-size: 21px; font-weight: 800; fill: #0F172A; }
    .subtitle { font-size: 12.5px; fill: #475569; }
    .panel-title { font-size: 15px; font-weight: 700; fill: #0F172A; }
    .panel-sub { font-size: 11px; fill: #64748B; }
    .group-label { font-size: 11.5px; font-weight: 700; fill: #1E293B; }
    .lang-tag { font-size: 9.5px; fill: #475569; }
    .val-label { font-size: 10.5px; fill: #1E293B; }
    .legend { font-size: 11.5px; font-weight: 600; fill: #334155; }
    .note { font-size: 10.5px; fill: #64748B; }
    </style>""",
    f'<rect width="{W}" height="{H}" class="bg"/>',
    '<text x="32" y="38" class="title">Real-World 4-Language Benchmark Suite — Shiki v0.15.2 vs Rust / Go / Node.js</text>',
    '<text x="32" y="58" class="subtitle">Lower is better on all bars · 100% checksum identity across all 10 metrics · Intel Xeon 2.30 GHz (4 cores), Linux x86-64 · 3 sequential outer runs (median)</text>',
]

# Legend
lx = 32
for lang in ORDER:
    parts.append(f'<rect x="{lx}" y="72" width="13" height="13" rx="3" fill="{COLORS[lang]}"/>')
    parts.append(f'<text x="{lx + 19}" y="83" class="legend">{esc(LABELS[lang])}</text>')
    lx += 195

# 4 Cards (2x2 grid)
# Top-left: 01_abstraction
parts.append('<rect x="28" y="100" width="576" height="345" rx="12" class="card"/>')
g01 = []
for key, label in [
    ("1A_loop_concrete", "1A Loop (Concrete)"),
    ("1B_iter_result", "1B Iter + Result/?"),
    ("1C_dyn_trait", "1C dyn Trait / Iface"),
]:
    m = {}
    for lang in ORDER:
        v = rt[lang][key]["median_ms"]
        base = rt[lang]["1A_loop_concrete"]["median_ms"]
        badge = "" if key == "1A_loop_concrete" else f"{v/base:.2f}x vs 1A"
        m[lang] = (v, badge)
    g01.append((label, m))
parts += hbar_group(
    46,
    126,
    540,
    "1. Zero-Cost Abstraction & dyn Trait (400k Orders)",
    "Ratio vs 1A shows abstraction penalty (1.00x = zero-cost)",
    g01,
    unit="ms",
)

# Top-right: 02_utf8_ja
parts.append('<rect x="616" y="100" width="576" height="345" rx="12" class="card"/>')
g02 = []
for key, label in [
    ("2A_ja_tokenize_freq", "2A Tokenize + Map"),
    ("2B_ja_html_slice", "2B HTML Esc + Slice"),
    ("2C_ja_regex", "2C Regex 「...」"),
]:
    m = {}
    r_v = rt["rust"][key]["median_ms"]
    for lang in ORDER:
        v = rt[lang][key]["median_ms"]
        badge = "1.0x" if lang == "rust" else f"{v/r_v:.1f}x vs Rust"
        m[lang] = (v, badge)
    g02.append((label, m))
parts += hbar_group(
    634,
    126,
    540,
    "2. Japanese Multi-byte UTF-8 Text (12k Docs)",
    "Real UTF-8 tokenization, HTML escaping, char-indexed slicing & regex",
    g02,
    unit="ms",
)

# Bottom-left: 03_concurrent_rc
parts.append('<rect x="28" y="462" width="576" height="352" rx="12" class="card"/>')
g03 = []
for key, label in [
    ("3A_single_thread", "3A 1-Thread (8k jobs)"),
    ("3A_parallel_4t", "3A 4-Worker Parallel"),
]:
    m = {}
    for lang in ORDER:
        v = rt[lang][key]["median_ms"]
        if key == "3A_parallel_4t":
            s1 = rt[lang]["3A_single_thread"]["median_ms"]
            badge = f"{s1/v:.2f}x scale"
        else:
            badge = ""
        m[lang] = (v, badge)
    g03.append((label, m))

# Add 3B p99 in same card (separate scale via normalized bar or show p99 directly!)
# Better: show 3A (ms) and 3B p99 (us) nicely by splitting or using a sub-section!
parts += hbar_group(
    46,
    488,
    540,
    "3. Concurrency, Atomic RC & Tail Latency (8k Jobs / 500 Reqs)",
    "Top: 1T vs 4T throughput (ms) · Bottom: p99 per-request drop latency (µs)",
    g03,
    unit="ms",
)
# Sub-bars for 3B p99 latency (µs)
m3b = {}
for lang in ORDER:
    p50 = rt[lang]["3B_p99_drop_us"]["median_ms"]
    p99 = rt[lang]["3B_p99_drop_us"]["p99_us"]
    m3b[lang] = (p99, f"p50={p50:.0f}µs, {p99/p50:.1f}x")
parts += hbar_group(
    46,
    688,
    540,
    "",
    "",
    [("3B p99 Drop (µs)", m3b)],
    unit="µs",
)

# Bottom-right: 04_db_json_html + Build metrics
parts.append('<rect x="616" y="462" width="576" height="352" rx="12" class="card"/>')
m4 = {}
for lang in ORDER:
    v = rt[lang]["4A_db_json_html"]["median_ms"]
    rps = 1000.0 / (v / 1000.0)
    p99 = rt[lang]["4A_db_json_html"]["p99_us"]
    m4[lang] = (v, f"{rps/1000:.1f}k rps, p99={p99:.0f}µs")

parts += hbar_group(
    634,
    488,
    540,
    "4. SQLite + HTML + JSON API (1,000 Reqs) & Build (#5)",
    "Top: end-to-end API pipeline (ms) · Bottom: compile time (s) & stripped size",
    [("4A API Pipeline (ms)", m4)],
    unit="ms",
)

# Build time & binary size compact table inside bottom-right card
ty = 656
parts.append(f'<text x="634" y="{ty}" class="group-label">5. Build Experience (01_abstraction / 04_db_json_html)</text>')
headers = ["Language", "Build Time (01 / 04)", "Stripped Size (01 / 04)", "Notes"]
hx = [634, 738, 882, 1044]
parts.append(f'<line x1="634" y1="{ty+8}" x2="1174" y2="{ty+8}" stroke="#CBD5E1" stroke-width="1"/>')
for x0, h in zip(hx, headers):
    parts.append(f'<text x="{x0}" y="{ty+24}" class="lang-tag" font-weight="700">{esc(h)}</text>')
parts.append(f'<line x1="634" y1="{ty+30}" x2="1174" y2="{ty+30}" stroke="#E2E8F0" stroke-width="1"/>')

rows = [
    (
        "Shiki v0.15.2",
        f'{bld["shiki"]["01_abstraction"]["build_s"]:.2f}s / {bld["shiki"]["04_db_json_html"]["build_s"]:.2f}s',
        f'{bld["shiki"]["01_abstraction"]["stripped_bytes"]/1024:.0f} KB / {bld["shiki"]["04_db_json_html"]["stripped_bytes"]/1024/1024:.2f} MB',
        "Cold AOT (per file)",
        COLORS["shiki"],
    ),
    (
        "Rust 1.100",
        f'{bld["rust"]["01_abstraction"]["build_s"]:.2f}s / {bld["rust"]["04_db_json_html"]["build_s"]:.2f}s',
        f'{bld["rust"]["01_abstraction"]["stripped_bytes"]/1024:.0f} KB / {bld["rust"]["04_db_json_html"]["stripped_bytes"]/1024:.0f} KB',
        f'Cold deps+4: {bld["rust"]["_full_cold_all4_s"]:.1f}s',
        COLORS["rust"],
    ),
    (
        "Go 1.24.3",
        f'{bld["go"]["01_abstraction"]["build_s"]:.2f}s / {bld["go"]["04_db_json_html"]["build_s"]:.2f}s',
        f'{bld["go"]["01_abstraction"]["stripped_bytes"]/1024/1024:.2f} MB / {bld["go"]["04_db_json_html"]["stripped_bytes"]/1024/1024:.2f} MB',
        "04 uses CGO sqlite3",
        COLORS["go"],
    ),
    (
        "Node.js v22",
        "0.00s (JIT)",
        "~100 MB runtime",
        "Built-in node:sqlite",
        COLORS["node"],
    ),
]
ry = ty + 48
for name, bt, sz, note, col in rows:
    parts.append(f'<circle cx="640" cy="{ry-4}" r="4" fill="{col}"/>')
    parts.append(f'<text x="650" y="{ry}" class="val-label" font-weight="700">{esc(name)}</text>')
    parts.append(f'<text x="738" y="{ry}" class="val-label">{esc(bt)}</text>')
    parts.append(f'<text x="882" y="{ry}" class="val-label">{esc(sz)}</text>')
    parts.append(f'<text x="1044" y="{ry}" class="note">{esc(note)}</text>')
    ry += 24

parts.append(
    '<text x="32" y="840" class="note">Source: ks250206/benchmarks-shiki/realworld/ · Reproducible via `python3 realworld/run_all.py` · All 4 languages link the same SQLite 3.45.1 / UTF-8 corpus</text>'
)
parts.append("</svg>\n")

OUT_SVG.write_text("\n".join(parts))
print(f"Wrote {OUT_SVG} ({OUT_SVG.stat().st_size} bytes)")
