#!/usr/bin/env node
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, statSync, writeFileSync, readdirSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { WASI } from 'node:wasi';

const __dirname = dirname(fileURLToPath(import.meta.url));
const OUT = join(__dirname, 'out');

const BENCHMARKS = [
  {
    name: 'sieve',
    label: 'Sieve of Eratosthenes',
    unit: 'N',
    scales: [
      { n: 10_000,     warmup: 5, runs: 15 },
      { n: 100_000,    warmup: 5, runs: 15 },
      { n: 1_000_000,  warmup: 3, runs: 11 },
      { n: 10_000_000, warmup: 2, runs: 7  },
    ],
  },
  {
    name: 'matmul',
    label: 'Dense f64 MatMul (i-k-j)',
    unit: 'N×N',
    scales: [
      { n: 64,  warmup: 5, runs: 15 },
      { n: 128, warmup: 5, runs: 15 },
      { n: 256, warmup: 3, runs: 11 },
      { n: 512, warmup: 1, runs: 5  },
    ],
  },
  {
    name: 'quicksort',
    label: 'Median-of-3 Quicksort (u32)',
    unit: 'N',
    scales: [
      { n: 1_000,     warmup: 5, runs: 15 },
      { n: 10_000,    warmup: 5, runs: 15 },
      { n: 100_000,   warmup: 3, runs: 11 },
      { n: 1_000_000, warmup: 2, runs: 7  },
    ],
  },
  {
    name: 'nqueens',
    label: 'Bitmask N-Queens',
    unit: 'N',
    scales: [
      { n: 10, warmup: 5, runs: 15 },
      { n: 11, warmup: 5, runs: 15 },
      { n: 12, warmup: 3, runs: 11 },
      { n: 13, warmup: 2, runs: 7  },
    ],
  },
  {
    name: 'chacha20',
    label: 'ChaCha20 Stream Mixing',
    unit: 'blocks (64B)',
    scales: [
      { n: 1_024,     warmup: 5, runs: 15 },
      { n: 16_384,    warmup: 5, runs: 15 },
      { n: 262_144,   warmup: 3, runs: 11 },
      { n: 1_048_576, warmup: 2, runs: 7  },
    ],
  },
];

const NATIVE_LANGS = [
  { id: 'asm',     label: 'Assembler (x86-64)' },
  { id: 'cpp',     label: 'C++ (Clang 18)' },
  { id: 'rust',    label: 'Rust (1.100)' },
  { id: 'blood',   label: 'Blood (0.0.24)' },
  { id: 'zig',     label: 'Zig (0.17.1)' },
  { id: 'odin',    label: 'Odin (2026-12)' },
  { id: 'v',       label: 'V (0.5.3)' },
  { id: 'go',      label: 'Go (1.24.3)' },
  { id: 'moonbit', label: 'MoonBit (native)' },
  { id: 'ocaml',   label: 'OCaml (5.4.0)' },
  { id: 'oxcaml',  label: 'OxCaml (5.4.0+ox)' },
  { id: 'nodejs',  label: 'Node.js (V8 22)' },
];

const WASM_LANGS = [
  { id: 'asm',        label: 'Assembler (WAT)',     file: 'asm.wasm',        kind: 'raw' },
  { id: 'cpp',        label: 'C++ (Clang wasm32)',  file: 'cpp.wasm',        kind: 'raw' },
  { id: 'rust',       label: 'Rust (wasm32)',       file: 'rust.wasm',       kind: 'raw' },
  { id: 'blood',      label: 'Blood (wasm32)',      file: 'blood.wasm',      kind: 'raw' },
  { id: 'zig',        label: 'Zig (wasm32)',        file: 'zig.wasm',        kind: 'raw' },
  { id: 'odin',       label: 'Odin (wasm32)',       file: 'odin.wasm',       kind: 'raw' },
  { id: 'v',          label: 'V (wasm backend)',    file: 'v.wasm',          kind: 'raw' },
  { id: 'go',         label: 'Go (wasip1)',         file: 'go.wasm',         kind: 'wasi_go' },
  { id: 'moonbit',    label: 'MoonBit (wasm)',      file: 'moonbit.wasm',    kind: 'raw' },
  { id: 'moonbit-gc', label: 'MoonBit (wasm-gc)',   file: 'moonbit-gc.wasm', kind: 'raw' },
  { id: 'ocaml',      label: 'OCaml (wasm_of_ocaml)', file: 'ocaml.cjs',     kind: 'wao_cli' },
];

function stats(samplesNs) {
  const sorted = [...samplesNs].sort((a, b) => a - b);
  const n = sorted.length;
  const median = n % 2 === 1 ? sorted[(n - 1) >> 1] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
  const min = sorted[0];
  const p95 = sorted[Math.min(n - 1, Math.floor(n * 0.95))];
  const mean = sorted.reduce((a, b) => a + b, 0) / n;
  return { median_ns: median, min_ns: min, p95_ns: p95, mean_ns: mean, samples_ns: samplesNs };
}

function collectSizes() {
  const sizes = { native: {}, wasm: {} };

  for (const l of NATIVE_LANGS) {
    if (l.id === 'nodejs') {
      const srcPath = join(__dirname, 'langs/nodejs/bench.mjs');
      const sz = statSync(srcPath).size;
      sizes.native[l.id] = { raw_bytes: sz, stripped_bytes: sz, note: 'JS source only (requires Node.js runtime)' };
      continue;
    }
    const rawPath = join(OUT, 'native', l.id);
    const stripPath = join(OUT, 'native_stripped', l.id);
    if (!existsSync(rawPath)) continue;
    sizes.native[l.id] = {
      raw_bytes: statSync(rawPath).size,
      stripped_bytes: existsSync(stripPath) ? statSync(stripPath).size : statSync(rawPath).size,
    };
  }

  for (const l of WASM_LANGS) {
    const p = join(OUT, 'wasm', l.file);
    if (!existsSync(p)) continue;
    if (l.kind === 'wao_cli') {
      // wasm_of_ocaml emits ocaml.mjs + ocaml.assets/*.wasm
      const assetsDir = join(OUT, 'wasm', 'ocaml.assets');
      let wasmBytes = 0;
      let wasmGzip = 0;
      let jsBytes = statSync(p).size;
      if (existsSync(assetsDir)) {
        for (const f of readdirSync(assetsDir)) {
          if (f.endsWith('.wasm')) {
            const buf = readFileSync(join(assetsDir, f));
            wasmBytes += buf.length;
            wasmGzip += gzipSync(buf, { level: 9 }).length;
          }
        }
      }
      sizes.wasm[l.id] = {
        raw_bytes: wasmBytes,
        gzip_bytes: wasmGzip,
        js_glue_bytes: jsBytes,
        note: `wasm (${wasmBytes}B) + JS glue (${jsBytes}B)`,
      };
    } else {
      const buf = readFileSync(p);
      sizes.wasm[l.id] = {
        raw_bytes: buf.length,
        gzip_bytes: gzipSync(buf, { level: 9 }).length,
      };
    }
  }
  return sizes;
}

function runNativeOne(langId, benchName, n, warmup, runs) {
  let cmd, args;
  if (langId === 'nodejs') {
    cmd = process.execPath;
    args = [join(__dirname, 'langs/nodejs/bench.mjs'), benchName, String(n), String(warmup), String(runs)];
  } else {
    cmd = join(OUT, 'native', langId);
    if (!existsSync(cmd)) return null;
    args = [benchName, String(n), String(warmup), String(runs)];
  }
  const stdout = execFileSync(cmd, args, { encoding: 'utf8', timeout: 300_000 }).trim();
  const parts = stdout.split(/\s+/);
  const checksum = parts[0];
  const samples = parts.slice(1).map(Number);
  return { checksum, ...stats(samples) };
}

async function loadWasmModule(lang) {
  const p = join(OUT, 'wasm', lang.file);
  if (!existsSync(p)) return null;
  if (lang.kind === 'wao_cli') {
    return { kind: 'wao_cli', path: p };
  }
  const bytes = readFileSync(p);
  if (lang.kind === 'wasi_go') {
    const wasi = new WASI({ version: 'preview1' });
    const { instance } = await WebAssembly.instantiate(bytes, wasi.getImportObject());
    wasi.initialize(instance);
    return { kind: 'instance', instance };
  }
  // raw freestanding wasm (provide empty wasi shim if any optional import exists)
  const mod = await WebAssembly.compile(bytes);
  const imports = {};
  for (const imp of WebAssembly.Module.imports(mod)) {
    if (!imports[imp.module]) imports[imp.module] = {};
    if (imp.kind === 'function') {
      imports[imp.module][imp.name] = () => 0;
    }
  }
  const instance = await WebAssembly.instantiate(mod, imports);
  if (typeof instance.exports.__wasm_call_ctors === 'function') {
    instance.exports.__wasm_call_ctors();
  }
  return { kind: 'instance', instance };
}

function runWasmOne(loaded, benchName, n, warmup, runs) {
  if (!loaded) return null;
  if (loaded.kind === 'wao_cli') {
    const stdout = execFileSync(process.execPath, [loaded.path, benchName, String(n), String(warmup), String(runs)], {
      encoding: 'utf8',
      timeout: 300_000,
    }).trim();
    const parts = stdout.split(/\s+/);
    const checksum = parts[0];
    const samples = parts.slice(1).map(Number);
    return { checksum, ...stats(samples) };
  }
  const fn = loaded.instance.exports[`bench_${benchName}`];
  if (typeof fn !== 'function') {
    throw new Error(`Missing export bench_${benchName}`);
  }
  for (let w = 0; w < warmup; w++) fn(n);
  const samples = [];
  let checksum = 0n;
  for (let r = 0; r < runs; r++) {
    const t0 = process.hrtime.bigint();
    const raw = fn(n);
    const t1 = process.hrtime.bigint();
    checksum = typeof raw === 'bigint' ? BigInt.asUintN(64, raw) : BigInt(raw >>> 0);
    samples.push(Number(t1 - t0));
  }
  return { checksum: checksum.toString(), ...stats(samples) };
}

async function main() {
  const verifyOnly = process.argv.includes('--verify');
  const onlyLang = process.argv.includes('--lang') ? process.argv[process.argv.indexOf('--lang') + 1] : null;

  const sizes = collectSizes();
  console.log('=== Binary & WASM Sizes ===');
  console.log('Native:', JSON.stringify(sizes.native, null, 2));
  console.log('WASM:', JSON.stringify(sizes.wasm, null, 2));

  // First compute golden checksums from C++ native
  const golden = {};
  console.log('\n=== Computing Golden Checksums (C++ Native) ===');
  for (const b of BENCHMARKS) {
    golden[b.name] = {};
    for (const s of b.scales) {
      const res = runNativeOne('cpp', b.name, s.n, 0, 1);
      golden[b.name][s.n] = res.checksum;
      console.log(`  ${b.name}(${s.n}) = ${res.checksum}`);
    }
  }

  const results = {
    meta: {
      timestamp: new Date().toISOString(),
      node_version: process.version,
      arch: process.arch,
      platform: process.platform,
    },
    benchmarks: BENCHMARKS,
    golden,
    sizes,
    native: {},
    wasm: {},
  };

  // Run Native benchmarks
  console.log('\n=== Running Native Benchmarks ===');
  for (const l of NATIVE_LANGS) {
    if (onlyLang && l.id !== onlyLang) continue;
    if (l.id !== 'nodejs' && !existsSync(join(OUT, 'native', l.id))) {
      console.log(`  [SKIP] native/${l.id} not built`);
      continue;
    }
    results.native[l.id] = {};
    for (const b of BENCHMARKS) {
      results.native[l.id][b.name] = {};
      for (const s of b.scales) {
        const w = verifyOnly ? 0 : s.warmup;
        const r = verifyOnly ? 1 : s.runs;
        if (verifyOnly && s.n === b.scales[b.scales.length - 1].n) continue; // quick verify
        try {
          const res = runNativeOne(l.id, b.name, s.n, w, r);
          const expected = golden[b.name][s.n];
          if (res.checksum !== expected) {
            console.error(`  [MISMATCH] native/${l.id} ${b.name}(${s.n}): got ${res.checksum}, expected ${expected}`);
            process.exitCode = 1;
          } else {
            const ms = (res.median_ns / 1e6).toFixed(3);
            console.log(`  native/${l.id.padEnd(10)} ${b.name.padEnd(10)} n=${String(s.n).padStart(8)}  median=${ms.padStart(10)} ms  OK`);
          }
          results.native[l.id][b.name][s.n] = res;
        } catch (err) {
          console.error(`  [ERROR] native/${l.id} ${b.name}(${s.n}):`, err.message);
          process.exitCode = 1;
        }
      }
    }
  }

  // Run WASM benchmarks (in V8 via Node.js)
  console.log('\n=== Running WASM Benchmarks (Node.js V8) ===');
  for (const l of WASM_LANGS) {
    if (onlyLang && l.id !== onlyLang) continue;
    const loaded = await loadWasmModule(l);
    if (!loaded) {
      console.log(`  [SKIP] wasm/${l.id} not built`);
      continue;
    }
    results.wasm[l.id] = {};
    for (const b of BENCHMARKS) {
      results.wasm[l.id][b.name] = {};
      for (const s of b.scales) {
        const w = verifyOnly ? 0 : s.warmup;
        const r = verifyOnly ? 1 : s.runs;
        if (verifyOnly && s.n === b.scales[b.scales.length - 1].n) continue;
        try {
          const res = runWasmOne(loaded, b.name, s.n, w, r);
          const expected = golden[b.name][s.n];
          if (res.checksum !== expected) {
            console.error(`  [MISMATCH] wasm/${l.id} ${b.name}(${s.n}): got ${res.checksum}, expected ${expected}`);
            process.exitCode = 1;
          } else {
            const ms = (res.median_ns / 1e6).toFixed(3);
            console.log(`  wasm/${l.id.padEnd(12)} ${b.name.padEnd(10)} n=${String(s.n).padStart(8)}  median=${ms.padStart(10)} ms  OK`);
          }
          results.wasm[l.id][b.name][s.n] = res;
        } catch (err) {
          console.error(`  [ERROR] wasm/${l.id} ${b.name}(${s.n}):`, err.message);
          process.exitCode = 1;
        }
      }
    }
  }

  if (!verifyOnly && !onlyLang) {
    const outPath = join(OUT, 'results.json');
    writeFileSync(outPath, JSON.stringify(results, null, 2));
    console.log(`\nSaved full benchmark results to ${outPath}`);
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
