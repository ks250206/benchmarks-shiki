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

  // --- 1. Core 8 suites (v0.14.2) tables ---
  const CORE_LANGS = [
    ["wasm/wasm_micro", "1.842s", "0.182s", "0.084s", "0.095s", "0.189s", "0.325s", "3.819s", "0.426s", true],
    ["scimark/scimark (MFLOPS)", "36.30", "332.67", "1019.26", "865.66", "713.31", "591.36", "19.35", "422.70", false],
    ["scimark/julia_micro", "2.843s", "0.346s", "0.166s", "0.059s", "0.208s", "0.381s", "9.017s", "0.500s", true],
    ["adbench/adbench", "0.192s", "0.050s", "0.022s", "0.015s", "0.072s", "0.168s", "0.313s", "0.445s", true],
    ["clbg/pidigits (N=10,000)", "5.154s", "3.859s", "4.975s", "5.570s", "26.077s", "16.772s", "9.327s", "8.390s", true],
    ["clbg/fasta", "0.237s", "0.054s", "0.014s", "0.016s", "0.038s", "0.120s", "0.233s", "0.141s", true],
    ["clbg/reverse_complement", "0.317s", "0.109s", "0.018s", "0.023s", "0.059s", "0.155s", "0.235s", "0.164s", true],
    ["clbg/k_nucleotide", "1.993s", "0.728s", "0.088s", "0.130s", "0.241s", "0.259s", "0.525s", "0.313s", false],
    ["clbg/regex_redux", "0.151s", "0.042s", "0.294s", "1.541s", "0.871s", "0.124s", "0.225s", "0.232s", true],
    ["db-benchmark (1M rows)", "8.567s", "3.103s", "0.947s", "1.521s", "2.092s", "1.612s", "6.734s", "2.604s", false],
    ["1brc (100k rows)", "0.223s", "0.138s", "0.011s", "0.017s", "1.401s", "0.117s", "0.146s", "0.103s", false],
    ["1brc (1M rows)", "1.937s", "1.364s", "0.068s", "0.139s", "13.069s", "0.442s", "1.186s", "0.376s", false],
  ];

  document.getElementById("core-lang-table").innerHTML = `
    <thead>
      <tr>
        <th>Benchmark</th>
        <th class="num">Shiki Interp</th>
        <th class="num">Shiki Native</th>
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
          <td class="num">${r[9] ? `<span class="tag-good">${r[2]}</span>` : `<strong>${r[2]}</strong>`}</td>
          <td class="num">${r[3]}</td>
          <td class="num">${r[4]}</td>
          <td class="num">${r[5]}</td>
          <td class="num">${r[6]}</td>
          <td class="num">${r[7]}</td>
          <td class="num">${r[8]}</td>
        </tr>
      `).join("")}
    </tbody>`;

  const CORE_TE = [
    ["/plaintext", "44,449", "57,500", "59,558", "16,223", "8,139"],
    ["/json", "50,554", "49,800", "58,903", "15,651", "9,730"],
    ["/db", "9,527", "9,599", "23,023", "8,506", "6,354"],
    ["/fortunes", "5,677", "5,859", "10,450", "5,802", "2,064"],
  ];
  document.getElementById("core-te-table").innerHTML = `
    <thead><tr><th>Endpoint</th><th class="num">Shiki Interp</th><th class="num">Shiki Native</th><th class="num">Go 1.24</th><th class="num">Node 24</th><th class="num">PyPy 7.3</th></tr></thead>
    <tbody>
      ${CORE_TE.map(r => `
        <tr>
          <td><code>${r[0]}</code></td>
          <td class="num">${r[1]}</td>
          <td class="num"><span class="tag-good">${r[2]}</span></td>
          <td class="num">${r[3]}</td>
          <td class="num">${r[4]}</td>
          <td class="num">${r[5]}</td>
        </tr>
      `).join("")}
    </tbody>`;

  const CORE_VT = [
    ["binary_search", "0.539s", "verified"],
    ["dutch_national_flag", "0.894s", "verified"],
    ["insertion_sort", "0.384s", "verified"],
    ["max_element", "0.373s", "verified"],
    ["kadane", "0.440s", "verified"],
    ["ring_buffer", "0.476s", "verified"],
  ];
  document.getElementById("core-vt-table").innerHTML = `
    <thead><tr><th>課題</th><th class="num">v0.14.2 Stage 2</th><th class="num">結果</th></tr></thead>
    <tbody>
      ${CORE_VT.map(r => `
        <tr>
          <td><code>${r[0]}</code></td>
          <td class="num"><strong>${r[1]}</strong></td>
          <td class="num"><span class="tag-good">${r[2]}</span></td>
        </tr>
      `).join("")}
    </tbody>`;

  const CORE_WASM = [
    ["wasm/wasm_micro", "0.204s", "51.6 KiB", "0.197s", "56.8 KiB", "0.134s", "13.7 KiB", "0.189s", "6.7 KiB"],
    ["scimark/scimark", "222.32", "162.6 KiB", "216.88", "168.8 KiB", "425.89", "45.8 KiB", "713.31", "18.3 KiB"],
    ["scimark/julia_micro", "0.513s", "117.1 KiB", "0.504s", "123.3 KiB", "0.261s", "31.2 KiB", "0.208s", "9.6 KiB"],
    ["adbench/adbench", "0.058s", "571.6 KiB", "0.056s", "577.7 KiB", "0.021s", "141.0 KiB", "0.072s", "35.9 KiB"],
    ["clbg/pidigits (10k)", ">60s", "505.9 KiB", ">60s", "512.1 KiB", "15.624s", "18.3 KiB", "26.077s", "14.0 KiB"],
    ["clbg/fasta", "0.056s", "69.4 KiB", "0.054s", "75.6 KiB", "0.023s", "20.9 KiB", "0.038s", "8.8 KiB"],
    ["clbg/reverse_complement", "0.106s", "119.4 KiB", "0.131s", "125.6 KiB", "0.059s", "38.1 KiB", "0.059s", "10.6 KiB"],
    ["clbg/k_nucleotide", "4.528s", "143.3 KiB", "4.379s", "149.5 KiB", "1.686s", "52.2 KiB", "0.241s", "15.3 KiB"],
    ["clbg/regex_redux", "0.219s", "1,132 KiB", "0.232s", "1,139 KiB", "0.241s", "38.2 KiB", "0.871s", "189.6 KiB"],
    ["db-benchmark (1M)", "10.912s", "504.3 KiB", "10.795s", "510.5 KiB", "2.997s", "178.3 KiB", "2.092s", "28.8 KiB"],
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
          <td class="num">${r[1]}</td><td class="num">${r[2]}</td>
          <td class="num">${r[3]}</td><td class="num">${r[4]}</td>
          <td class="num"><strong>${r[5]}</strong></td><td class="num">${r[6]}</td>
          <td class="num">${r[7]}</td><td class="num">${r[8]}</td>
        </tr>
      `).join("")}
    </tbody>`;

  // --- 2. LangArena 50 (dynamic JSON fetch) ---
  async function loadLangArena() {
    try {
      const res = await fetch("./reports/data/2026-12-31-v0.14.0-0.14.2-langarena.json");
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
        { label: "Shiki v0.14.1 (local)", v: 22.6, kind: "shiki" },
        { label: "Shiki v0.14.2 (local)", v: 22.4, kind: "shiki" },
        { label: "Shiki v0.14.0 (local)", v: 20.4, kind: "shiki" },
      ];
      renderBars(document.getElementById("la-score-bars"), scores.map(s => ({
        label: s.label,
        pct: s.v,
        valText: s.v.toFixed(1),
        color: s.kind === "shiki" ? "var(--accent)" : s.kind === "local" ? "var(--accent-2)" : "var(--bar-ref)",
        strong: s.kind === "shiki",
      })));

      const r0 = data.run_js["shiki-0.14.0"].tasks;
      const r1 = data.run_js["shiki-0.14.1"].tasks;
      const r2 = data.run_js["shiki-0.14.2"].tasks;
      const rr = data.run_js["rust"].tasks;
      const rg = data.run_js["go"].tasks;
      const rn = data.run_js["node"].tasks;

      const tasks = Object.keys(r0).map((name, idx) => {
        const s0 = r0[name].time_s;
        const s1 = r1[name].time_s;
        const s2 = r2[name].time_s;
        const rust = rr[name].time_s;
        const go = rg[name].time_s;
        const node = rn[name].time_s;
        return {
          idx, name, cat: name.split("::")[0],
          s0, s1, s2, rust, go, node,
          speedup: s0 / s2, vsRust: s2 / rust, vsGo: s2 / go,
        };
      });

      // Category bars
      const catMap = {};
      tasks.forEach(t => (catMap[t.cat] ||= []).push(t));
      const catRows = Object.entries(catMap).map(([cat, list]) => ({
        cat, n: list.length, vsGo: gmean(list.map(x => x.vsGo)),
      })).sort((a, b) => a.vsGo - b.vsGo);

      renderBars(document.getElementById("la-cat-bars"), catRows.map(c => ({
        label: `${c.cat} (${c.n})`,
        pct: Math.max(4, (Math.log10(Math.max(1.05, c.vsGo)) / Math.log10(40)) * 100),
        valText: `${c.vsGo.toFixed(2)}×`,
        color: c.vsGo <= 2.5 ? "var(--good)" : c.vsGo <= 10 ? "var(--accent-2)" : "var(--accent)",
        strong: c.vsGo <= 2.5,
      })));

      // Top speedups
      const topUp = [...tasks].sort((a, b) => b.speedup - a.speedup).slice(0, 8);
      renderBars(document.getElementById("la-up-bars"), topUp.map(t => ({
        label: t.name,
        pct: (Math.log10(t.speedup) / Math.log10(12)) * 100,
        valText: `${t.speedup.toFixed(2)}×`,
        color: "var(--good)",
        strong: t.speedup >= 1.4,
      })));

      // test.js table
      const tjOrder = ["rust", "go", "node", "pypy3", "shiki-0.14.2", "shiki-0.14.1", "shiki-0.14.0", "cpython"];
      const tjLabels = {
        "rust": "Rust 1.100", "go": "Go 1.27", "node": "Node.js 22", "pypy3": "PyPy3 7.3",
        "shiki-0.14.2": "Shiki v0.14.2", "shiki-0.14.1": "Shiki v0.14.1", "shiki-0.14.0": "Shiki v0.14.0", "cpython": "CPython 3.12",
      };
      document.getElementById("la-testjs-table").innerHTML = `
        <thead><tr><th>対象</th><th class="num">計測合計</th><th class="num">実時間</th><th class="num">Peak RSS</th></tr></thead>
        <tbody>
          ${tjOrder.filter(k => data.test_js[k]).map(k => {
            const m = data.test_js[k];
            const isShiki = k.startsWith("shiki");
            return `<tr class="${isShiki ? "row-highlight" : ""}">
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
        if (sort === "speedup_desc") list.sort((a, b) => b.speedup - a.speedup);
        else if (sort === "speedup_asc") list.sort((a, b) => a.speedup - b.speedup);
        else if (sort === "vs_go_asc") list.sort((a, b) => a.vsGo - b.vsGo);
        else if (sort === "vs_rust_asc") list.sort((a, b) => a.vsRust - b.vsRust);
        else if (sort === "s2_desc") list.sort((a, b) => b.s2 - a.s2);
        else list.sort((a, b) => a.idx - b.idx);

        countEl.textContent = `${list.length} / ${tasks.length}`;
        tbody.innerHTML = list.map(t => {
          const spBadge = t.speedup >= 1.15
            ? `<span class="tag-good">${t.speedup.toFixed(2)}×</span>`
            : t.speedup <= 0.85
              ? `<span class="tag-bad">${t.speedup.toFixed(2)}×</span>`
              : `${t.speedup.toFixed(2)}×`;
          const goCell = t.vsGo <= 1.05
            ? `<span class="tag-good">${t.vsGo.toFixed(2)}×</span>`
            : `${t.vsGo.toFixed(2)}×`;
          return `<tr>
            <td><code>${t.name}</code></td>
            <td class="num">${t.s0.toFixed(2)}</td>
            <td class="num">${t.s1.toFixed(2)}</td>
            <td class="num"><strong>${t.s2.toFixed(2)}</strong></td>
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
      document.getElementById("la-tbody").innerHTML = `<tr><td colspan="9">データの読み込みに失敗しました (${err.message})</td></tr>`;
    }
  }

  // --- 3. 13-language lang-bench (dynamic JSON fetch) ---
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
