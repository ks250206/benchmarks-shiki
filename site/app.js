(() => {
  "use strict";

  const GH_BASE = "https://github.com/ks250206/benchmarks-shiki/blob/main";

  // --- Theme toggle ---
  const root = document.documentElement;
  const savedTheme = localStorage.getItem("benchmarks-shiki-theme");
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = savedTheme || (prefersDark ? "dark" : "light");

  const themeBtn = document.getElementById("theme-toggle");
  function updateThemeLabel() {
    themeBtn.textContent = root.dataset.theme === "dark" ? "ライト表示" : "ダーク表示";
  }
  updateThemeLabel();
  themeBtn.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("benchmarks-shiki-theme", root.dataset.theme);
    updateThemeLabel();
  });

  // --- Navigation & Hash routing ---
  const VIEWS = ["overview", "core", "langarena", "langbench", "reports"];
  function setView(view) {
    const target = VIEWS.includes(view) ? view : "overview";
    document.querySelectorAll(".view-panel").forEach(el => {
      el.classList.toggle("active", el.id === `view-${target}`);
    });
    document.querySelectorAll(".nav-tab").forEach(btn => {
      btn.classList.toggle("active", btn.dataset.view === target);
    });
    if (location.hash !== `#${target}`) {
      history.replaceState(null, "", `#${target}`);
    }
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  document.querySelectorAll(".nav-tab").forEach(btn => {
    btn.addEventListener("click", () => setView(btn.dataset.view));
  });
  document.querySelectorAll("[data-jump]").forEach(el => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      setView(el.dataset.jump);
    });
  });
  document.getElementById("brand-home").addEventListener("click", (e) => {
    e.preventDefault();
    setView("overview");
  });
  window.addEventListener("hashchange", () => setView(location.hash.replace(/^#/, "")));
  setView(location.hash.replace(/^#/, "") || "overview");

  // --- Lightbox for all figures ---
  const lightbox = document.getElementById("lightbox");
  const lightboxImg = document.getElementById("lightbox-img");
  document.querySelectorAll(".figure-card img").forEach(img => {
    img.addEventListener("click", () => {
      lightboxImg.src = img.src;
      lightboxImg.alt = img.alt;
      lightbox.classList.add("open");
    });
  });
  lightbox.addEventListener("click", () => lightbox.classList.remove("open"));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") lightbox.classList.remove("open");
  });

  // --- Helpers ---
  function gmean(arr) {
    return Math.exp(arr.reduce((a, b) => a + Math.log(b), 0) / arr.length);
  }

  function renderBars(container, rows) {
    container.innerHTML = rows.map(r => `
      <div class="hbar-row">
        <div class="hbar-label ${r.strong ? "strong" : ""}" title="${r.label}">${r.label}</div>
        <div class="hbar-track">
          <div class="hbar-fill" style="width:${Math.max(2, Math.min(100, r.pct)).toFixed(1)}%;background:${r.color}"></div>
        </div>
        <div class="hbar-val ${r.strong ? "strong" : ""}">${r.valText}</div>
      </div>
    `).join("");
  }

  // --- 1. Core 8 suites (v0.15.1 PR #1251) tables ---
  const CORE_LANGS = [
    ["wasm/wasm_micro", "0.188s", "0.137s", "1.37×", "0.084s", "0.095s", "0.189s", "0.325s", "3.819s", "0.426s", true],
    ["scimark/scimark (MFLOPS)", "418.10", "493.06", "1.18×", "1019.26", "865.66", "713.31", "591.36", "19.35", "422.70", true],
    ["scimark/julia_micro", "0.264s", "0.239s", "1.10×", "0.166s", "0.059s", "0.208s", "0.381s", "9.017s", "0.500s", true],
    ["adbench/adbench", "0.040s", "0.039s", "1.03×", "0.022s", "0.015s", "0.072s", "0.168s", "0.313s", "0.445s", true],
    ["clbg/pidigits (N=10,000)", "3.664s", "3.643s", "1.01×", "4.975s", "5.570s", "26.077s", "16.772s", "9.327s", "8.390s", true],
    ["clbg/fasta", "0.049s", "0.047s", "1.04×", "0.014s", "0.016s", "0.038s", "0.120s", "0.233s", "0.141s", true],
    ["clbg/reverse_complement", "0.088s", "0.089s", "0.99×", "0.018s", "0.023s", "0.059s", "0.155s", "0.235s", "0.164s", false],
    ["clbg/k_nucleotide", "0.285s", "0.300s", "0.95×", "0.088s", "0.130s", "0.241s", "0.259s", "0.525s", "0.313s", false],
    ["clbg/regex_redux", "0.038s", "0.036s", "1.06×", "0.294s", "1.541s", "0.871s", "0.124s", "0.225s", "0.232s", true],
    ["db-benchmark (1M rows)", "1.738s", "1.739s", "1.00×", "0.947s", "1.521s", "2.092s", "1.612s", "6.734s", "2.604s", true],
    ["1brc (100k rows)", "0.079s", "0.087s", "0.91×", "0.011s", "0.017s", "1.401s", "0.117s", "0.146s", "0.103s", false],
    ["1brc (1M rows)", "0.743s", "0.785s", "0.95×", "0.068s", "0.139s", "13.069s", "0.442s", "1.186s", "0.376s", false],
  ];

  document.getElementById("core-lang-table").innerHTML = `
    <thead>
      <tr>
        <th>Benchmark</th>
        <th class="num">v0.15.1 Nat</th>
        <th class="num">v0.15.2 Nat</th>
        <th class="num">.1→.2</th>
        <th class="num">Go 1.24</th>
        <th class="num">MoonBit Nat</th>
        <th class="num">MoonBit GC</th>
        <th class="num">Node.js 24</th>
        <th class="num">CPython 3.12</th>
        <th class="num">PyPy 7.3</th>
      </tr>
    </thead>
    <tbody>
      ${CORE_LANGS.map(r => `
        <tr>
          <td><code>${r[0]}</code></td>
          <td class="num">${r[1]}</td>
          <td class="num">${r[10] ? `<span class="tag-good">${r[2]}</span>` : `<strong>${r[2]}</strong>`}</td>
          <td class="num">${r[3]}</td>
          <td class="num">${r[4]}</td>
          <td class="num">${r[5]}</td>
          <td class="num">${r[6]}</td>
          <td class="num">${r[7]}</td>
          <td class="num">${r[8]}</td>
          <td class="num">${r[9]}</td>
        </tr>
      `).join("")}
    </tbody>`;

  const CORE_TE = [
    ["/plaintext", "63,777", "61,426", "19,479", "59,558", "16,223", true],
    ["/json", "58,214", "61,933", "15,126", "58,903", "15,651", true],
    ["/db", "10,743", "10,065", "6,295", "23,023", "8,506", true],
    ["/fortunes", "6,455", "6,306", "4,146", "10,450", "5,802", true],
  ];
  document.getElementById("core-te-table").innerHTML = `
    <thead><tr><th>Endpoint</th><th class="num">v0.15.1 Nat</th><th class="num">v0.15.2 Nat</th><th class="num">v0.15.2 run</th><th class="num">Go 1.24</th><th class="num">Node 24</th></tr></thead>
    <tbody>
      ${CORE_TE.map(r => `
        <tr>
          <td><code>${r[0]}</code></td>
          <td class="num">${r[1]}</td>
          <td class="num">${r[6] ? `<span class="tag-good">${r[2]}</span>` : `<strong>${r[2]}</strong>`}</td>
          <td class="num">${r[3]}</td>
          <td class="num">${r[4]}</td>
          <td class="num">${r[5]}</td>
        </tr>
      `).join("")}
    </tbody>`;

  const CORE_VT = [
    ["binary_search", "0.447s", "0.455s", "verified"],
    ["dutch_national_flag", "0.822s", "0.701s", "verified"],
    ["insertion_sort", "0.351s", "0.314s", "verified"],
    ["max_element", "0.378s", "0.329s", "verified"],
    ["kadane", "0.400s", "0.336s", "verified"],
    ["ring_buffer", "0.415s", "0.359s", "verified"],
  ];
  document.getElementById("core-vt-table").innerHTML = `
    <thead><tr><th>課題</th><th class="num">v0.15.1</th><th class="num">v0.15.2</th><th class="num">結果</th></tr></thead>
    <tbody>
      ${CORE_VT.map(r => `
        <tr>
          <td><code>${r[0]}</code></td>
          <td class="num">${r[1]}</td>
          <td class="num"><strong>${r[2]}</strong></td>
          <td class="num"><span class="tag-good">${r[3]}</span></td>
        </tr>
      `).join("")}
    </tbody>`;

  const CORE_WASM = [
    ["wasm/wasm_micro", "0.188s", "22.9 KiB", "0.195s", "28.1 KiB", "0.169s", "12.3 KiB", "0.189s", "6.7 KiB"],
    ["scimark/scimark", "230.92", "60.7 KiB", "228.56", "66.9 KiB", "387.81", "37.9 KiB", "713.31", "18.3 KiB"],
    ["scimark/julia_micro", "0.535s", "46.6 KiB", "0.486s", "52.8 KiB", "0.277s", "27.8 KiB", "0.208s", "9.6 KiB"],
    ["adbench/adbench", "0.049s", "124.4 KiB", "0.051s", "130.5 KiB", "0.028s", "99.4 KiB", "0.072s", "35.9 KiB"],
    ["clbg/pidigits (10k)", "9.638s", "479.2 KiB", "9.666s", "485.4 KiB", "7.241s (PB)", "14.4 KiB", "26.077s", "14.0 KiB"],
    ["clbg/fasta", "0.033s", "26.7 KiB", "0.037s", "32.8 KiB", "0.021s", "16.7 KiB", "0.038s", "8.8 KiB"],
    ["clbg/reverse_complement", "0.085s", "41.1 KiB", "0.085s", "47.3 KiB", "0.065s", "29.8 KiB", "0.059s", "10.6 KiB"],
    ["clbg/k_nucleotide", "0.351s", "73.0 KiB", "0.367s", "79.2 KiB", "0.334s", "58.0 KiB", "0.241s", "15.3 KiB"],
    ["clbg/regex_redux", "0.202s", "1,047 KiB", "0.232s", "1,054 KiB", "0.352s", "30.3 KiB", "0.871s", "189.6 KiB"],
    ["db-benchmark (1M)", "6.987s (1.13×)", "185.9 KiB", "5.568s (1.24×)", "192.0 KiB", "3.713s", "160.0 KiB", "2.092s", "28.8 KiB"],
  ];
  document.getElementById("core-wasm-table").innerHTML = `
    <thead>
      <tr>
        <th>Benchmark</th>
        <th class="num">WASI p1</th><th class="num">p1 Size</th>
        <th class="num">WASI p2</th><th class="num">p2 Size</th>
        <th class="num">Shiki WasmGC</th><th class="num">GC Size</th>
        <th class="num">MoonBit GC</th><th class="num">Mbt Size</th>
      </tr>
    </thead>
    <tbody>
      ${CORE_WASM.map(r => `
        <tr>
          <td><code>${r[0]}</code></td>
          <td class="num"><strong>${r[1]}</strong></td><td class="num">${r[2]}</td>
          <td class="num">${r[3]}</td><td class="num">${r[4]}</td>
          <td class="num"><strong>${r[5]}</strong></td><td class="num">${r[6]}</td>
          <td class="num">${r[7]}</td><td class="num">${r[8]}</td>
        </tr>
      `).join("")}
    </tbody>`;

  // --- 2. LangArena 50 (dynamic JSON fetch) ---
  async function loadLangArena() {
    try {
      const res = await fetch("./reports/data/2027-01-02-v0.14.0-0.15.2-langarena.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      // Score bars
      const scores = [
        { label: "Rust (local / board)", v: 90.6, kind: "local" },
        { label: "C++ / G++ (board)", v: 88.4, kind: "board" },
        { label: "C / GCC (board)", v: 87.1, kind: "board" },
        { label: "Zig (board)", v: 80.9, kind: "board" },
        { label: "Java / OpenJDK (board)", v: 79.9, kind: "board" },
        { label: "Go 1.27 (local)", v: 72.5, kind: "local" },
        { label: "Swift (board)", v: 57.8, kind: "board" },
        { label: "Node.js 22 / V8 (local)", v: 51.7, kind: "local" },
        { label: "Python / PyPy (board)", v: 43.3, kind: "board" },
        { label: "Shiki v0.15.2 PR#1261", v: 42.8, kind: "shiki-latest" },
        { label: "Shiki v0.15.1 PR#1251", v: 37.2, kind: "shiki" },
        { label: "Shiki v0.15.0 PR#1236", v: 29.9, kind: "shiki" },
        { label: "Shiki v0.14.3 (local)", v: 24.5, kind: "shiki" },
        { label: "Shiki v0.14.0 (local)", v: 20.4, kind: "shiki" },
      ];
      renderBars(document.getElementById("la-score-bars"), scores.map(s => ({
        label: s.label,
        pct: s.v,
        valText: s.v.toFixed(1),
        color: s.kind === "shiki-latest" ? "var(--good)" : s.kind === "shiki" ? "var(--accent)" : s.kind === "local" ? "var(--accent-2)" : "var(--bar-ref)",
        strong: s.kind.startsWith("shiki"),
      })));

      const r0 = data.run_js["shiki-0.14.0"].tasks;
      const r3 = data.run_js["shiki-0.14.3"].tasks;
      const r50 = data.run_js["shiki-0.15.0"].tasks;
      const r51 = data.run_js["shiki-0.15.1"].tasks;
      const r52 = data.run_js["shiki-0.15.2"].tasks;
      const rr = data.run_js["rust"].tasks;
      const rg = data.run_js["go"].tasks;
      const rn = data.run_js["node"].tasks;

      const tasks = Object.keys(r0).map((name, idx) => {
        const s0 = r0[name].time_s;
        const s3 = r3[name].time_s;
        const s50 = r50[name].time_s;
        const s51 = r51[name].time_s;
        const s52 = r52[name].time_s;
        const rust = rr[name].time_s;
        const go = rg[name].time_s;
        const node = rn[name].time_s;
        return {
          idx, name, cat: name.split("::")[0],
          s0, s3, s50, s51, s52, rust, go, node,
          sp5152: s51 / s52, sp052: s0 / s52, vsRust: s52 / rust, vsGo: s52 / go,
        };
      });

      // Category bars (v0.15.1 vs Go)
      const catMap = {};
      tasks.forEach(t => (catMap[t.cat] ||= []).push(t));
      const catRows = Object.entries(catMap).map(([cat, list]) => ({
        cat, n: list.length, vsGo: gmean(list.map(x => x.vsGo)),
      })).sort((a, b) => a.vsGo - b.vsGo);

      renderBars(document.getElementById("la-cat-bars"), catRows.map(c => ({
        label: `${c.cat} (${c.n})`,
        pct: Math.max(4, (Math.log10(Math.max(1.05, c.vsGo)) / Math.log10(20)) * 100),
        valText: `${c.vsGo.toFixed(2)}×`,
        color: c.vsGo <= 2.5 ? "var(--good)" : c.vsGo <= 6 ? "var(--accent-2)" : "var(--accent)",
        strong: c.vsGo <= 2.5,
      })));

      // Top speedups v0.15.0 -> v0.15.1 (log scale)
      const topUp = [...tasks].sort((a, b) => b.sp5152 - a.sp5152).slice(0, 8);
      renderBars(document.getElementById("la-up-bars"), topUp.map(t => ({
        label: t.name,
        pct: (Math.log10(Math.max(1.1, t.sp5152)) / Math.log10(20)) * 100,
        valText: `${t.sp5152.toFixed(2)}×`,
        color: "var(--good)",
        strong: t.sp5152 >= 2.5,
      })));

      // test.js table
      const tjOrder = ["rust", "go", "shiki-0.15.2", "node", "pypy3", "shiki-0.15.1", "shiki-0.15.0", "shiki-0.14.3", "shiki-0.14.0", "cpython"];
      const tjLabels = {
        "rust": "Rust 1.100", "go": "Go 1.27", "node": "Node.js 22", "pypy3": "PyPy3 7.3",
        "shiki-0.15.2": "Shiki v0.15.2", "shiki-0.15.1": "Shiki v0.15.1", "shiki-0.15.0": "Shiki v0.15.0", "shiki-0.14.3": "Shiki v0.14.3", "shiki-0.14.0": "Shiki v0.14.0", "cpython": "CPython 3.12",
      };
      document.getElementById("la-testjs-table").innerHTML = `
        <thead><tr><th>対象</th><th class="num">計測合計</th><th class="num">実時間</th><th class="num">Peak RSS</th></tr></thead>
        <tbody>
          ${tjOrder.filter(k => data.test_js[k]).map(k => {
            const m = data.test_js[k];
            const isShiki = k.startsWith("shiki");
            return `<tr class="${k === "shiki-0.15.2" ? "row-highlight" : ""}">
              <td>${isShiki ? `<strong>${tjLabels[k]}</strong>` : tjLabels[k]}</td>
              <td class="num">${m.summary_s.toFixed(3)}s</td>
              <td class="num">${m.wall_s.toFixed(3)}s</td>
              <td class="num">${m.peak_rss_mib.toFixed(1)} MiB</td>
            </tr>`;
          }).join("")}
        </tbody>`;

      // Category filter & interactive 50-task table
      const catSel = document.getElementById("la-cat-select");
      Object.keys(catMap).forEach(c => {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = `${c} (${catMap[c].length})`;
        catSel.appendChild(opt);
      });

      const searchEl = document.getElementById("la-search");
      const sortEl = document.getElementById("la-sort-select");
      const tbody = document.getElementById("la-tbody");
      const countEl = document.getElementById("la-count");

      function renderTaskTable() {
        const q = searchEl.value.trim().toLowerCase();
        const cat = catSel.value;
        const sort = sortEl.value;
        let list = tasks.filter(t => (cat === "ALL" || t.cat === cat) && t.name.toLowerCase().includes(q));
        if (sort === "sp5152_desc") list.sort((a, b) => b.sp5152 - a.sp5152);
        else if (sort === "sp5152_asc") list.sort((a, b) => a.sp5152 - b.sp5152);
        else if (sort === "sp052_desc") list.sort((a, b) => b.sp052 - a.sp052);
        else if (sort === "vs_go_asc") list.sort((a, b) => a.vsGo - b.vsGo);
        else if (sort === "vs_rust_asc") list.sort((a, b) => a.vsRust - b.vsRust);
        else if (sort === "s52_desc") list.sort((a, b) => b.s52 - a.s52);
        else list.sort((a, b) => a.idx - b.idx);

        countEl.textContent = `${list.length} / ${tasks.length}`;
        tbody.innerHTML = list.map(t => {
          const spBadge = t.sp5152 >= 1.25
            ? `<span class="tag-good">${t.sp5152.toFixed(2)}×</span>`
            : t.sp5152 <= 0.90
              ? `<span class="tag-bad">${t.sp5152.toFixed(2)}×</span>`
              : `${t.sp5152.toFixed(2)}×`;
          const goCell = t.vsGo <= 1.05
            ? `<span class="tag-good">${t.vsGo.toFixed(2)}×</span>`
            : `${t.vsGo.toFixed(2)}×`;
          return `<tr>
            <td><code>${t.name}</code></td>
            <td class="num">${t.s0.toFixed(2)}</td>
            <td class="num">${t.s50.toFixed(2)}</td>
            <td class="num">${t.s51.toFixed(2)}</td>
            <td class="num"><strong>${t.s52.toFixed(2)}</strong></td>
            <td class="num">${spBadge}</td>
            <td class="num">${t.rust.toFixed(2)}</td>
            <td class="num">${t.go.toFixed(2)}</td>
            <td class="num">${t.node.toFixed(2)}</td>
            <td class="num">${goCell}</td>
          </tr>`;
        }).join("");
      }

      searchEl.addEventListener("input", renderTaskTable);
      catSel.addEventListener("change", renderTaskTable);
      sortEl.addEventListener("change", renderTaskTable);
      renderTaskTable();
    } catch (err) {
      document.getElementById("la-tbody").innerHTML = `<tr><td colspan="10">データの読み込みに失敗しました (${err.message})</td></tr>`;
    }
  }

  // --- 3. 13-language lang-bench (v0.15.0 vs v0.15.1 same-VM table + dynamic JSON fetch) ---
  const LB_V143_ROWS = [
    ["sieve (10M)", "89.70", "76.61", "1.17×", "138.88", "139.56", "1.00×", "232.38", "261.10", "0.89×"],
    ["matmul (512)", "85.39", "82.80", "1.03×", "440.13", "458.09", "0.96×", "980.48", "1017.62", "0.96×"],
    ["quicksort (1M)", "204.36", "191.96", "1.06×", "212.25", "212.53", "1.00×", "285.57", "286.59", "1.00×"],
    ["nqueens (13)", "100.46", "101.69", "0.99×", "96.84", "96.64", "1.00×", "77.26", "77.59", "1.00×"],
    ["chacha20 (1M)", "205.00", "205.33", "1.00×", "235.92", "235.20", "1.00×", "344.39", "353.37", "0.97×"],
    ["幾何平均 (vs .1)", "—", "—", "1.05×", "—", "—", "0.99×", "—", "—", "0.96×"],
    ["バイナリサイズ", "861 KB", "843 KB", "-2.1%", "24.1 KB", "24.1 KB", "0.0%", "33.6 KB", "33.6 KB", "0.0%"],
  ];
  const lbV143El = document.getElementById("lb-v143-table");
  if (lbV143El) {
    lbV143El.innerHTML = `
      <thead>
        <tr>
          <th>種目 / 指標</th>
          <th class="num">Native v15.1</th><th class="num">Native v15.2</th><th class="num">比</th>
          <th class="num">WasmGC v15.1</th><th class="num">WasmGC v15.2</th><th class="num">比</th>
          <th class="num">WASI p1 v15.1</th><th class="num">WASI p1 v15.2</th><th class="num">比</th>
        </tr>
      </thead>
      <tbody>
        ${LB_V143_ROWS.map((r, idx) => `<tr class="${idx >= 5 ? "row-highlight" : ""}">
          <td><code>${r[0]}</code></td>
          <td class="num">${r[1]}</td><td class="num"><strong>${r[2]}</strong></td><td class="num">${r[3]}</td>
          <td class="num">${r[4]}</td><td class="num"><strong>${r[5]}</strong></td><td class="num">${r[6]}</td>
          <td class="num">${r[7]}</td><td class="num"><strong>${r[8]}</strong></td><td class="num">${r[9]}</td>
        </tr>`).join("")}
      </tbody>`;
  }

  const LB_MAX_SCALE = { sieve: "10000000", matmul: "512", quicksort: "1000000", nqueens: "13", chacha20: "1048576" };
  const LB_LABELS = {
    asm: "Assembler", cpp: "C++ (Clang)", rust: "Rust 1.100", blood: "Blood 0.0.24",
    zig: "Zig 0.17", odin: "Odin", v: "V 0.5", go: "Go 1.24",
    moonbit: "MoonBit", "moonbit-gc": "MoonBit GC", ocaml: "OCaml 5.4", oxcaml: "OxCaml",
    nodejs: "Node.js 22", shiki: "Shiki v0.14.2", "shiki-gc": "Shiki WasmGC",
  };

  async function loadLangBench() {
    try {
      const res = await fetch("./lang-bench/out/results.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      let curTarget = "native";
      let curBench = "geomean";

      const cppBase = {};
      Object.entries(LB_MAX_SCALE).forEach(([b, sc]) => {
        cppBase[b] = data.native.cpp[b][sc].median_ns;
      });

      function renderLB() {
        const group = data[curTarget] || {};
        const langs = Object.keys(group);
        const rows = [];

        langs.forEach(lang => {
          const entry = group[lang];
          if (curBench === "geomean") {
            const ratios = [];
            for (const [b, sc] of Object.entries(LB_MAX_SCALE)) {
              const cell = curTarget === "wasmtime" ? entry[b] : entry[b]?.[sc];
              if (!cell || !cell.median_ns) return;
              ratios.push(cell.median_ns / cppBase[b]);
            }
            if (ratios.length === 5) {
              rows.push({ lang, label: LB_LABELS[lang] || lang, val: gmean(ratios), unit: "ratio" });
            }
          } else {
            const sc = LB_MAX_SCALE[curBench];
            const cell = curTarget === "wasmtime" ? entry[curBench] : entry[curBench]?.[sc];
            if (cell && cell.median_ns) {
              rows.push({
                lang, label: LB_LABELS[lang] || lang,
                val: cell.median_ns / 1e6,
                ratio: cell.median_ns / cppBase[curBench],
                unit: "ms",
              });
            }
          }
        });

        rows.sort((a, b) => a.val - b.val);
        const maxVal = Math.max(...rows.map(r => r.val), 1e-6);

        renderBars(document.getElementById("lb-bars"), rows.map(r => {
          const isShiki = r.lang.startsWith("shiki");
          const pct = curBench === "geomean"
            ? (Math.log10(Math.max(1.02, r.val * 1.4)) / Math.log10(Math.max(2, maxVal * 1.4))) * 100
            : (Math.log10(Math.max(1.1, r.val + 1)) / Math.log10(maxVal + 1)) * 100;
          return {
            label: r.label,
            pct,
            valText: r.unit === "ratio" ? `${r.val.toFixed(2)}×` : `${r.val.toFixed(1)} ms`,
            color: isShiki ? "var(--accent)" : r.lang === "cpp" ? "var(--good)" : "var(--accent-2)",
            strong: isShiki,
          };
        }));

        document.getElementById("lb-table").innerHTML = `
          <thead>
            <tr>
              <th>順位</th>
              <th>言語</th>
              <th class="num">${curBench === "geomean" ? "対 C++ Native 幾何平均" : "中央値 (ms)"}</th>
              ${curBench !== "geomean" ? '<th class="num">対 C++ Native</th>' : ""}
            </tr>
          </thead>
          <tbody>
            ${rows.map((r, i) => {
              const isShiki = r.lang.startsWith("shiki");
              return `<tr class="${isShiki ? "row-highlight" : ""}">
                <td class="num">${i + 1}</td>
                <td>${isShiki ? `<span class="tag-shiki">${r.label}</span>` : r.label}</td>
                <td class="num"><strong>${r.unit === "ratio" ? `${r.val.toFixed(2)}×` : `${r.val.toFixed(2)} ms`}</strong></td>
                ${curBench !== "geomean" ? `<td class="num">${r.ratio.toFixed(2)}×</td>` : ""}
              </tr>`;
            }).join("")}
          </tbody>`;
      }

      document.querySelectorAll("#lb-target-seg .seg-btn").forEach(btn => {
        btn.addEventListener("click", () => {
          document.querySelectorAll("#lb-target-seg .seg-btn").forEach(b => b.classList.remove("active"));
          btn.classList.add("active");
          curTarget = btn.dataset.target;
          renderLB();
        });
      });
      document.querySelectorAll("#lb-bench-seg .seg-btn").forEach(btn => {
        btn.addEventListener("click", () => {
          document.querySelectorAll("#lb-bench-seg .seg-btn").forEach(b => b.classList.remove("active"));
          btn.classList.add("active");
          curBench = btn.dataset.bench;
          renderLB();
        });
      });
      renderLB();
    } catch (err) {
      document.getElementById("lb-bars").textContent = `データの読み込みに失敗しました (${err.message})`;
    }
  }

  // --- 4. Reports Archive ---
  const REPORTS = [
    ["2027-01-02", "Shiki v0.15.3 (PR #1281)", "4 スイート総合", "LangArena 初の PyPy (43.3) 突破 (Score 43.4 / 601.9s)・20/50 参照言語超え・NeuralNet 2.43× (-51s)・BWTEncode 2.30×・realworld 日本語 Map 1.57×・TE shiki run /plaintext 19.6k PB", "reports/2027-01-02-v0.15.3-pr1281-benchmark.md", "reports/data/2027-01-02-v0.15.3-pr1281-all.json"],
    ["2027-01-02", "Shiki v0.15.2 vs Rust / Go / Node", "実用 4 言語ベンチ", "抽象化コスト (1B 6.0× / 1C 6.6×)・日本語 UTF-8 (html.escape 5 パス検出)・4 コア並列 2.86× (#1) & RC p99 ジッタ 2.66×・SQLite+HTML+JSON API・ビルド体験", "reports/2027-01-02-realworld-4lang-benchmark.md", "reports/data/2027-01-02-realworld-4lang.json"],
    ["2027-01-02", "Shiki v0.15.2 (PR #1261)", "3 スイート総合", "LangArena 初の 700 秒切り (670s)・Score 42.8 (+5.6 pt)・lang-bench Native 1.003× vs C++ 完全同等・SciMark 493 MFLOPS (PyPy 超え)・TE /json 61.9k (Go 超え)", "reports/2027-01-02-v0.15.2-pr1261-benchmark.md", "reports/data/2027-01-02-v0.15.2-pr1261-all.json"],
    ["2027-01-01", "Shiki v0.15.1 (PR #1251)", "3 スイート総合", "LangArena 初の 1,000 秒切り (949s)・Score 37.2 (+7.3 pt)・lang-bench Native 1.05× vs C++・TE /plaintext 63.8k (#1, Go 超え)・db-bench 1.41× PB", "reports/2027-01-01-v0.15.1-pr1251-benchmark.md", "reports/data/2027-01-01-v0.15.1-pr1251-all.json"],
    ["2027-01-01", "Shiki v0.15.0 (PR #1236)", "3 スイート総合", "LangArena 合計半減 (2,008s)・Score 29.9・WASI db-bench 1.72×・TE /plaintext 57.3k & /json 55.1k PB・WasmGC 1.03×", "reports/2027-01-01-v0.15.0-pr1236-benchmark.md", "reports/data/2027-01-01-v0.15.0-pr1236-all.json"],
    ["2026-12-31", "Shiki v0.14.3", "3 スイート総合", "主要 8 スイート 12/12 更新・WASI pidigits 9.58s & -48〜-78% 小型化・LangArena 24.5・lang-bench 比較", "reports/2026-12-31-v0.14.3-benchmark.md", "reports/data/2026-12-31-v0.14.3-all.json"],
    ["2026-12-31", "Shiki v0.14.0–v0.14.2", "LangArena 50", "公式 LangArena 50 タスク 3 バージョン比較 & Rust / Go / Node / PyPy3 / CPython 横断比較", "reports/2026-12-31-v0.14.0-0.14.2-langarena.md", "reports/data/2026-12-31-v0.14.0-0.14.2-langarena.json"],
    ["2026-12-31", "Shiki v0.14.2", "主要 8 スイート", "v0.14.1 リグレッション解消・WasmGC SciMark 425.9 MFLOPS・TechEmpower 過去最高", "reports/2026-12-31-v0.14.2-benchmark.md", null],
    ["2026-12-27", "13 言語 (Shiki v0.14.2 含む)", "lang-bench", "13 言語 × Native & WebAssembly 同一ロジック 5 種目比較（GIF・グラフ 5 枚付）", "lang-bench/reports/benchmark-report.md", "lang-bench/out/results.json"],
    ["2026-12-30", "Shiki v0.14.1", "主要 8 スイート", "Native / Wasm 改善と v0.14.1 リグレッション 3 件の検出レポート", "reports/2026-12-30-v0.14.1-benchmark.md", null],
    ["2026-12-28", "Shiki v0.14.0", "主要 8 スイート", "v0.14.0 正式版ベンチマーク・v0.10.0 からの累積推移", "reports/2026-12-28-v0.14.0-benchmark.md", null],
    ["2026-12-28", "Shiki v0.14.0", "最適化戦略", "実測ベース高速化戦略ドキュメント", "reports/2026-12-28-v0.14.0-speedup-strategy.md", null],
    ["2026-12-28", "Shiki v0.14.0-rc", "主要 8 スイート", "v0.14.0 リリース候補版ベンチマーク", "reports/2026-12-28-v0.14.0-rc-benchmark.md", null],
    ["2026-12-27", "Shiki v0.13.0", "主要 8 スイート", "v0.13.0 ベンチマークおよびスケーリング検証", "reports/2026-12-27-v0.13.0-benchmark.md", null],
    ["2026-12-25", "Shiki v0.10.0", "主要 8 スイート", "初回ベースライン・計算量スケーリング検証", "reports/2026-12-25-v0.10.0-benchmark.md", null],
  ];

  document.getElementById("reports-tbody").innerHTML = REPORTS.map(([date, ver, kind, desc, md, json]) => `
    <tr>
      <td class="num">${date}</td>
      <td><strong>${ver}</strong></td>
      <td><span class="tag-shiki">${kind}</span></td>
      <td style="white-space:normal;min-width:260px">${desc}</td>
      <td>
        <a href="${GH_BASE}/${md}" target="_blank" rel="noopener">Markdown</a>
        ${json ? ` · <a href="./${json}" target="_blank" rel="noopener">JSON</a>` : ""}
      </td>
    </tr>
  `).join("");

  loadLangArena();
  loadLangBench();
})();
