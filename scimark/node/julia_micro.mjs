#!/usr/bin/env node
// Julia Microbenchmarks in Node.js: reference for scimark/julia_micro.shiki.

const MASK31 = 2147483647;

function lcgNext(state) {
  return (Math.imul(state, 1103515245) + 12345) & MASK31;
}

function fib(n) {
  if (n < 2) return n;
  return fib(n - 1) + fib(n - 2);
}

function parseHex(s) {
  let acc = 0;
  for (let i = 0; i < s.length; i++) {
    const code = s.charCodeAt(i);
    let digit;
    if (code >= 48 && code <= 57) digit = code - 48;
    else if (code >= 97 && code <= 102) digit = code - 87;
    else digit = code - 55;
    acc = acc * 16 + digit;
  }
  return acc;
}

function parseIntegers(trials) {
  let state = 42, ok = 0;
  for (let i = 0; i < trials; i++) {
    state = lcgNext(state);
    const hexStr = state.toString(16);
    if (parseHex(hexStr) === state) ok++;
  }
  return ok;
}

function mandelPoint(cr, ci) {
  let zr = cr, zi = ci;
  for (let n = 0; n < 80; n++) {
    if (zr * zr + zi * zi > 4.0) return n;
    const nr = zr * zr - zi * zi + cr;
    const ni = 2.0 * zr * zi + ci;
    zr = nr;
    zi = ni;
  }
  return 80;
}

function mandelPerf() {
  let total = 0;
  for (let r = 0; r < 26; r++) {
    const cr = -2.0 + r * 0.1;
    for (let i = 0; i < 21; i++) {
      const ci = -1.0 + i * 0.1;
      total += mandelPoint(cr, ci);
    }
  }
  return total;
}

function qsortRec(a, lo, hi) {
  let i = lo, j = hi;
  const pivot = a[((lo + hi) / 2) | 0];
  while (i <= j) {
    while (a[i] < pivot) i++;
    while (a[j] > pivot) j--;
    if (i <= j) {
      const tmp = a[i]; a[i] = a[j]; a[j] = tmp;
      i++; j--;
    }
  }
  if (lo < j) qsortRec(a, lo, j);
  if (i < hi) qsortRec(a, i, hi);
}

function quicksortPerf(n) {
  let state = 12345;
  const arr = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    state = lcgNext(state);
    arr[i] = state / MASK31;
  }
  qsortRec(arr, 0, n - 1);
  for (let i = 1; i < n; i++) {
    if (arr[i - 1] > arr[i]) return false;
  }
  return true;
}

function piSum() {
  let total = 0.0;
  for (let t = 0; t < 500; t++) {
    total = 0.0;
    for (let k = 1; k <= 10000; k++) {
      total += 1.0 / (k * k);
    }
  }
  return total;
}

function matMulSmall(a, b, rows, inner, cols) {
  const out = new Float64Array(rows * cols);
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < cols; j++) {
      let s = 0.0;
      for (let k = 0; k < inner; k++) s += a[i * inner + k] * b[k * cols + j];
      out[i * cols + j] = s;
    }
  }
  return out;
}

function randMatStat(t) {
  const n = 5;
  let state = 98765;
  const v = new Float64Array(t);
  const w = new Float64Array(t);
  for (let i = 0; i < t; i++) {
    const p = new Float64Array(n * 4 * n);
    for (let k = 0; k < n * 4 * n; k++) {
      state = lcgNext(state);
      p[k] = state / MASK31 - 0.5;
    }
    const pt = new Float64Array(4 * n * n);
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < 4 * n; c++) pt[c * n + r] = p[r * (4 * n) + c];
    }
    const m1 = matMulSmall(p, pt, n, 4 * n, n);
    const m2 = matMulSmall(m1, m1, n, n, n);
    const m4 = matMulSmall(m2, m2, n, n, n);
    let tr = 0.0;
    for (let d = 0; d < n; d++) tr += m4[d * n + d];
    v[i] = tr;
    w[i] = tr * 0.5;
  }
  let meanV = 0.0, meanW = 0.0;
  for (let i = 0; i < t; i++) { meanV += v[i]; meanW += w[i]; }
  meanV /= t; meanW /= t;
  let varV = 0.0, varW = 0.0;
  for (let i = 0; i < t; i++) {
    const dv = v[i] - meanV, dw = w[i] - meanW;
    varV += dv * dv; varW += dw * dw;
  }
  return [Math.sqrt(varV / (t - 1)) / meanV, Math.sqrt(varW / (t - 1)) / meanW];
}

function randMatMul(n) {
  let state = 54321;
  const a = new Array(n), b = new Array(n);
  for (let i = 0; i < n; i++) {
    const ra = new Float64Array(n), rb = new Float64Array(n);
    for (let j = 0; j < n; j++) {
      state = lcgNext(state); ra[j] = state / MASK31;
      state = lcgNext(state); rb[j] = state / MASK31;
    }
    a[i] = ra; b[i] = rb;
  }
  const bt = new Array(n);
  for (let j = 0; j < n; j++) {
    const col = new Float64Array(n);
    for (let i = 0; i < n; i++) col[i] = b[i][j];
    bt[j] = col;
  }
  let acc = 0.0;
  for (let i = 0; i < n; i++) {
    const ai = a[i];
    for (let j = 0; j < n; j++) {
      const btj = bt[j];
      let s = 0.0;
      for (let k = 0; k < n; k++) s += ai[k] * btj[k];
      if (i === j) acc += s;
    }
  }
  return acc;
}

function benchMs(name, runs, work) {
  work();
  let bestNs = 1n << 62n;
  for (let i = 0; i < runs; i++) {
    const t0 = process.hrtime.bigint();
    work();
    const dt = process.hrtime.bigint() - t0;
    if (dt < bestNs) bestNs = dt;
  }
  console.log(`${name}: ${(Number(bestNs) / 1e6).toFixed(3)} ms`);
}

function check(cond, what) {
  if (!cond) throw new Error(what);
}

check(fib(20) === 6765, "fib(20) == 6765");
check(parseIntegers(1000) === 1000, "parse_integers(1000) == 1000");
check(mandelPerf() === 14791, "mandel_perf() == 14791");
check(quicksortPerf(5000), "quicksort_perf(5000)");
check(Math.abs(piSum() - 1.6448340718480652) < 1e-12, "pi_sum");

console.log("Julia Microbenchmarks (Node.js, best of 5 runs)");
benchMs("recursion_fibonacci (fib 20)", 5, () => fib(20));
benchMs("parse_integers (1000 hex)", 5, () => parseIntegers(1000));
benchMs("userfunc_mandelbrot", 5, () => mandelPerf());
benchMs("recursion_quicksort (5000)", 5, () => quicksortPerf(5000));
benchMs("iteration_pi_sum", 5, () => piSum());
benchMs("matrix_statistics (t=1000)", 5, () => randMatStat(1000));
benchMs("matrix_multiply (200x200)", 3, () => randMatMul(200));
