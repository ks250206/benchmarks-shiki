#!/usr/bin/env node
// Measure Shiki v0.14.2 (Stage 2 Native AOT, WASI p1 on Wasmtime, WasmGC on Node.js V8)
// and merge verified results + binary/WASM sizes into out/results.json.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const OUT = join(__dirname, 'out');
const CWASM = join(OUT, 'cwasm');
mkdirSync(CWASM, { recursive: true });

const WASMTIME = process.env.WASMTIME || join(process.env.HOME, '.local/bin/wasmtime');
const SHIKI_HOST_MJS = process.env.SHIKI_HOST_MJS || '/tmp/shiki-lang/crates/shiki-cli/src/backend/wasmgc/host.mjs';
const RESULTS_PATH = join(OUT, 'results.json');
const results = JSON.parse(readFileSync(RESULTS_PATH, 'utf8'));

function stats(samplesNs) {
  const sorted = [...samplesNs].sort((a, b) => a - b);
  const n = sorted.length;
  const median = n % 2 === 1 ? sorted[(n - 1) >> 1] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
  const min = sorted[0];
  const p95 = sorted[Math.min(n - 1, Math.floor(n * 0.95))];
  const mean = sorted.reduce((a, b) => a + b, 0) / n;
  return { median_ns: median, min_ns: min, p95_ns: p95, mean_ns: mean, samples_ns: samplesNs };
}

function parseAllLines(stdout, label) {
  const out = {};
  for (const rawLine of stdout.trim().split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    const parts = line.split(/\s+/);
    if (parts.length < 4) continue;
    const bench = parts[0];
    const n = Number(parts[1]);
    const checksum = parts[2];
    const samples = parts.slice(3).map(Number);
    const expected = results.golden?.[bench]?.[n];
    if (!expected) continue;
    if (checksum !== expected) {
      throw new Error(`[MISMATCH] ${label} ${bench}(${n}): got ${checksum}, expected ${expected}`);
    }
    const st = stats(samples);
    out[bench] ||= {};
    out[bench][n] = { checksum, ...st };
    console.log(`  ${label.padEnd(16)} ${bench.padEnd(10)} n=${String(n).padStart(8)}  median=${(st.median_ns / 1e6).toFixed(3).padStart(10)} ms  OK`);
  }
  return out;
}

async function main() {
  // 1. Collect Sizes
  const natPath = join(OUT, 'native', 'shiki');
  const natStripPath = join(OUT, 'native_stripped', 'shiki');
  if (existsSync(natPath)) {
    results.sizes.native.shiki = {
      raw_bytes: statSync(natPath).size,
      stripped_bytes: existsSync(natStripPath) ? statSync(natStripPath).size : statSync(natPath).size,
    };
  }
  const wasiPath = join(OUT, 'wasm', 'shiki.wasm');
  if (existsSync(wasiPath)) {
    const buf = readFileSync(wasiPath);
    results.sizes.wasm.shiki = {
      raw_bytes: buf.length,
      gzip_bytes: gzipSync(buf, { level: 9 }).length,
      note: 'WASI p1 (Wasmtime 52 AOT)',
    };
  }
  const gcPath = join(OUT, 'wasm', 'shiki-gc.wasm');
  if (existsSync(gcPath)) {
    const buf = readFileSync(gcPath);
    results.sizes.wasm['shiki-gc'] = {
      raw_bytes: buf.length,
      gzip_bytes: gzipSync(buf, { level: 9 }).length,
      note: 'WasmGC (Node.js V8)',
    };
  }

  // 2. Measure Shiki Native AOT
  if (existsSync(natPath)) {
    console.log('=== Measuring Shiki v0.14.2 Native AOT ===');
    results.native.shiki = {};
    for (const b of results.benchmarks) {
      results.native.shiki[b.name] = {};
      for (const s of b.scales) {
        const stdout = execFileSync(natPath, [b.name, String(s.n), String(s.warmup), String(s.runs)], {
          encoding: 'utf8',
          timeout: 300_000,
        }).trim();
        const parts = stdout.split(/\s+/);
        const checksum = parts[0];
        const samples = parts.slice(1).map(Number);
        const expected = results.golden[b.name][s.n];
        if (checksum !== expected) {
          throw new Error(`[MISMATCH] native/shiki ${b.name}(${s.n}): got ${checksum}, expected ${expected}`);
        }
        const st = stats(samples);
        results.native.shiki[b.name][s.n] = { checksum, ...st };
        console.log(`  native/shiki     ${b.name.padEnd(10)} n=${String(s.n).padStart(8)}  median=${(st.median_ns / 1e6).toFixed(3).padStart(10)} ms  OK`);
      }
    }
  }

  // 3. Measure Shiki WasmGC on Node.js V8
  if (existsSync(gcPath) && existsSync(SHIKI_HOST_MJS)) {
    console.log('\n=== Measuring Shiki v0.14.2 WasmGC (Node.js V8) ===');
    const hostMod = await import(pathToFileURL(SHIKI_HOST_MJS).href);
    const wasmBytes = readFileSync(gcPath);
    let captured = '';
    await hostMod.run(wasmBytes, {
      permissions: { clock: true, async: true },
      stdout: (chunk) => { captured += chunk; },
      stderr: (chunk) => { process.stderr.write(chunk); },
    });
    results.wasm['shiki-gc'] = parseAllLines(captured, 'wasm/shiki-gc');
  }

  // 4. Measure Shiki WASI p1 on Wasmtime 52.0.1 AOT
  if (existsSync(wasiPath)) {
    console.log('\n=== Measuring Shiki v0.14.2 WASI p1 (Wasmtime 52 AOT) ===');
    const cwasmPath = join(CWASM, 'shiki.cwasm');
    const wtFlags = ['-W', 'gc=y,function-references=y,exceptions=y,max-wasm-stack=8388608'];
    execFileSync(WASMTIME, ['compile', ...wtFlags, wasiPath, '-o', cwasmPath], { stdio: 'pipe' });
    const stdout = execFileSync(
      WASMTIME,
      ['run', '--allow-precompiled', ...wtFlags, '--env=SHIKI_WASI_CLOCK=1', cwasmPath],
      { encoding: 'utf8', timeout: 600_000 }
    );
    const parsed = parseAllLines(stdout, 'wasi/shiki');
    results.wasm.shiki = parsed;
    results.wasmtime ||= {};
    results.wasmtime.shiki = {};
    for (const b of results.benchmarks) {
      const maxN = b.scales[b.scales.length - 1].n;
      if (parsed[b.name]?.[maxN]) {
        results.wasmtime.shiki[b.name] = {
          n: maxN,
          median_ns: parsed[b.name][maxN].median_ns,
          samples_ns: parsed[b.name][maxN].samples_ns,
        };
      }
    }
  }

  writeFileSync(RESULTS_PATH, JSON.stringify(results, null, 2));
  console.log('\nUpdated out/results.json with Shiki v0.14.2 measurements!');
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
