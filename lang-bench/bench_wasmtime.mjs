#!/usr/bin/env node
// Cross-check WASM execution speed on Wasmtime 52.0.1 (Cranelift AOT .cwasm) at max scale
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const OUT = join(__dirname, 'out');
const CWASM = join(OUT, 'cwasm');
mkdirSync(CWASM, { recursive: true });

const WASMTIME = process.env.WASMTIME || join(process.env.HOME, '.local/bin/wasmtime');
const RESULTS_PATH = join(OUT, 'results.json');
const results = JSON.parse(readFileSync(RESULTS_PATH, 'utf8'));

const LANGS = [
  { id: 'asm',        file: 'asm.wasm',        gc: false },
  { id: 'cpp',        file: 'cpp.wasm',        gc: false },
  { id: 'rust',       file: 'rust.wasm',       gc: false },
  { id: 'blood',      file: 'blood.wasm',      gc: false },
  { id: 'zig',        file: 'zig.wasm',        gc: false },
  { id: 'odin',       file: 'odin.wasm',       gc: false },
  { id: 'v',          file: 'v.wasm',          gc: false },
  { id: 'moonbit',    file: 'moonbit.wasm',    gc: false },
  { id: 'moonbit-gc', file: 'moonbit-gc.wasm', gc: true  },
];

function median(arr) {
  const s = [...arr].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 === 1 ? s[m] : (s[m - 1] + s[m]) / 2;
}

const wtResults = {};
console.log('=== Precompiling .wasm -> .cwasm (Wasmtime AOT) ===');
for (const l of LANGS) {
  const src = join(OUT, 'wasm', l.file);
  if (!existsSync(src)) continue;
  const dst = join(CWASM, `${l.id}.cwasm`);
  const flags = l.gc ? ['-W', 'gc=y', '-W', 'function-references=y'] : [];
  execFileSync(WASMTIME, ['compile', ...flags, src, '-o', dst], { stdio: 'pipe' });
}

console.log('=== Running Wasmtime AOT Cross-Check (Max Scale, 1 warmup + 5 runs) ===');
for (const l of LANGS) {
  const dst = join(CWASM, `${l.id}.cwasm`);
  if (!existsSync(dst)) continue;
  const flags = l.gc ? ['-W', 'gc=y', '-W', 'function-references=y'] : [];
  wtResults[l.id] = {};
  for (const b of results.benchmarks) {
    const maxN = b.scales[b.scales.length - 1].n;
    const expected = results.golden[b.name][maxN];
    const runs = (l.id === 'v' && b.name === 'matmul') ? 3 : 5;
    const samples = [];
    for (let r = -1; r < runs; r++) {
      const t0 = process.hrtime.bigint();
      const out = execFileSync(
        WASMTIME,
        ['run', '--allow-precompiled', ...flags, '--invoke', `bench_${b.name}`, dst, String(maxN)],
        { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 300_000 }
      ).trim();
      const t1 = process.hrtime.bigint();
      const got = BigInt.asUintN(64, BigInt(out)).toString();
      if (got !== expected) {
        throw new Error(`Wasmtime mismatch ${l.id} ${b.name}(${maxN}): got ${got}, expected ${expected}`);
      }
      if (r >= 0) samples.push(Number(t1 - t0));
    }
    const med = median(samples);
    wtResults[l.id][b.name] = { n: maxN, median_ns: med, samples_ns: samples };
    console.log(`  wasmtime/${l.id.padEnd(11)} ${b.name.padEnd(10)} n=${String(maxN).padStart(8)}  median=${(med / 1e6).toFixed(2).padStart(9)} ms  OK`);
  }
}

results.wasmtime = wtResults;
writeFileSync(RESULTS_PATH, JSON.stringify(results, null, 2));
console.log('Updated results.json with Wasmtime AOT cross-check.');
