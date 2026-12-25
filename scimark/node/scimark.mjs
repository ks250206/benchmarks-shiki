#!/usr/bin/env node
// SciMark 2.0 in Node.js: reference for scimark/scimark.shiki.

const PI = 3.14159265358979323846;
const LCG_A = 1103515245;
const LCG_C = 12345;
const LCG_M = 2147483647;

function nowSec(t0) {
  return Number(process.hrtime.bigint() - t0) / 1e9;
}

function rngNew(seed) {
  return { state: seed & LCG_M };
}

function rngNextF64(r) {
  // Use BigInt-free safe integer math: max state * LCG_A < 2^62? No, 2^31 * 1.1e9 = 2.3e18 > 2^53!
  // Use BigInt for exact 64-bit integer LCG matching Shiki/Go/Python.
  const s = Number((BigInt(r.state) * 1103515245n + 12345n) & 2147483647n);
  r.state = s;
  return s / LCG_M;
}

function rngVec(n, r) {
  const v = new Float64Array(n);
  for (let i = 0; i < n; i++) v[i] = rngNextF64(r);
  return v;
}

function rngMat(m, n, r) {
  const mat = new Array(m);
  for (let i = 0; i < m; i++) mat[i] = rngVec(n, r);
  return mat;
}

function intLog2(n) {
  let k = 1, log = 0;
  while (k < n) { k *= 2; log++; }
  return log;
}

function fftBitreverse(n, data) {
  let j = 0;
  for (let i = 0; i < n - 1; i++) {
    const ii = i << 1;
    const jj = j << 1;
    let k = n >> 1;
    if (i < j) {
      const tr = data[ii], ti = data[ii + 1];
      data[ii] = data[jj]; data[ii + 1] = data[jj + 1];
      data[jj] = tr; data[jj + 1] = ti;
    }
    while (k <= j) { j -= k; k >>= 1; }
    j += k;
  }
}

function fftTransformInternal(n, data, direction) {
  if (n <= 1) return;
  const logn = intLog2(n);
  fftBitreverse(n, data);
  let dual = 1;
  for (let bit = 0; bit < logn; bit++) {
    let wReal = 1.0, wImag = 0.0;
    const theta = 2.0 * direction * PI / (2.0 * dual);
    const s = Math.sin(theta);
    const t = Math.sin(theta / 2.0);
    const s2 = 2.0 * t * t;
    const step = 2 * dual;

    for (let b = 0; b < n; b += step) {
      const i = 2 * b, j = 2 * (b + dual);
      const wdReal = data[j], wdImag = data[j + 1];
      data[j] = data[i] - wdReal;
      data[j + 1] = data[i + 1] - wdImag;
      data[i] += wdReal;
      data[i + 1] += wdImag;
    }

    for (let a = 1; a < dual; a++) {
      const tmpReal = wReal - s * wImag - s2 * wReal;
      const tmpImag = wImag + s * wReal - s2 * wImag;
      wReal = tmpReal;
      wImag = tmpImag;
      for (let b2 = 0; b2 < n; b2 += step) {
        const i = 2 * (b2 + a), j = 2 * (b2 + a + dual);
        const z1Real = data[j], z1Imag = data[j + 1];
        const wdReal = wReal * z1Real - wImag * z1Imag;
        const wdImag = wReal * z1Imag + wImag * z1Real;
        data[j] = data[i] - wdReal;
        data[j + 1] = data[i + 1] - wdImag;
        data[i] += wdReal;
        data[i + 1] += wdImag;
      }
    }
    dual *= 2;
  }
}

function benchFft(n, minSeconds) {
  const xInit = rngVec(2 * n, rngNew(101010));
  const x = new Float64Array(xInit);
  let cycles = 1, elapsed = 0.0;
  while (true) {
    const t0 = process.hrtime.bigint();
    for (let c = 0; c < cycles; c++) {
      fftTransformInternal(n, x, -1.0);
      fftTransformInternal(n, x, 1.0);
      const norm = 1.0 / n;
      for (let i = 0; i < 2 * n; i++) x[i] *= norm;
    }
    elapsed = nowSec(t0);
    if (elapsed >= minSeconds) break;
    cycles *= 2;
  }
  let diff = 0.0;
  for (let i = 0; i < 2 * n; i++) {
    const d = x[i] - xInit[i];
    diff += d * d;
  }
  const rms = Math.sqrt(diff / (2 * n));
  if (rms > 1e-10) throw new Error(`FFT verification failed: rms=${rms}`);
  const flops = (5.0 * n - 2.0) * intLog2(n) + 2.0 * (n + 1.0);
  return flops * cycles / elapsed * 1e-6;
}

function sorExecute(omega, g, numIterations) {
  const m = g.length, n = g[0].length;
  const omegaOverFour = omega * 0.25;
  const oneMinusOmega = 1.0 - omega;
  const mm1 = m - 1, nm1 = n - 1;
  for (let p = 0; p < numIterations; p++) {
    for (let i = 1; i < mm1; i++) {
      const gi = g[i], gim1 = g[i - 1], gip1 = g[i + 1];
      for (let j = 1; j < nm1; j++) {
        gi[j] = omegaOverFour * (gim1[j] + gip1[j] + gi[j - 1] + gi[j + 1]) + oneMinusOmega * gi[j];
      }
    }
  }
}

function benchSor(n, minSeconds) {
  const g = rngMat(n, n, rngNew(101010));
  let cycles = 1, elapsed = 0.0;
  while (true) {
    const t0 = process.hrtime.bigint();
    sorExecute(1.25, g, cycles);
    elapsed = nowSec(t0);
    if (elapsed >= minSeconds) break;
    cycles *= 2;
  }
  const nf = n - 1;
  return nf * nf * cycles * 6.0 / elapsed * 1e-6;
}

function montecarloIntegrate(numSamples) {
  // Exact 31-bit LCG: use 32-bit imul! Since (state * 1103515245 + 12345) & 0x7fffffff
  // only depends on low 31 bits, Math.imul is exact AND blazing fast!
  let state = 113;
  let under = 0;
  for (let i = 0; i < numSamples; i++) {
    state = (Math.imul(state, LCG_A) + LCG_C) & LCG_M;
    const x = state / LCG_M;
    state = (Math.imul(state, LCG_A) + LCG_C) & LCG_M;
    const y = state / LCG_M;
    if (x * x + y * y <= 1.0) under++;
  }
  return (under / numSamples) * 4.0;
}

function benchMontecarlo(minSeconds) {
  let cycles = 1024, elapsed = 0.0, piEst = 0.0;
  while (true) {
    const t0 = process.hrtime.bigint();
    piEst = montecarloIntegrate(cycles);
    elapsed = nowSec(t0);
    if (elapsed >= minSeconds) break;
    cycles *= 2;
  }
  if (Math.abs(piEst - PI) > 0.1) throw new Error(`MonteCarlo verification failed: pi=${piEst}`);
  return cycles * 4.0 / elapsed * 1e-6;
}

function sparseMatmul(y, val, row, col, x, numIterations) {
  const m = row.length - 1;
  for (let it = 0; it < numIterations; it++) {
    for (let r = 0; r < m; r++) {
      let sum = 0.0;
      const rowR = row[r], rowRp1 = row[r + 1];
      for (let i = rowR; i < rowRp1; i++) {
        sum += x[col[i]] * val[i];
      }
      y[r] = sum;
    }
  }
}

function benchSparse(n, nz, minSeconds) {
  const r = rngNew(101010);
  const x = rngVec(n, r);
  const y = new Float64Array(n);
  const nr = (nz / n) | 0;
  const anz = nr * n;
  const val = rngVec(anz, r);
  const col = new Int32Array(anz);
  const row = new Int32Array(n + 1);
  for (let i = 0; i < n; i++) {
    const rowr = row[i];
    row[i + 1] = rowr + nr;
    const step = nr > 0 && ((i / nr) | 0) >= 1 ? ((i / nr) | 0) : 1;
    for (let j = 0; j < nr; j++) col[rowr + j] = (j * step) % n;
  }
  let cycles = 1, elapsed = 0.0;
  while (true) {
    const t0 = process.hrtime.bigint();
    sparseMatmul(y, val, row, col, x, cycles);
    elapsed = nowSec(t0);
    if (elapsed >= minSeconds) break;
    cycles *= 2;
  }
  return anz * 2.0 * cycles / elapsed * 1e-6;
}

function luFactor(a) {
  const m = a.length, n = a[0].length;
  const minMN = m < n ? m : n;
  const pivot = new Int32Array(minMN);
  for (let j = 0; j < minMN; j++) {
    let jp = j;
    let t = Math.abs(a[j][j]);
    for (let i = j + 1; i < m; i++) {
      const ab = Math.abs(a[i][j]);
      if (ab > t) { jp = i; t = ab; }
    }
    pivot[j] = jp;
    if (a[jp][j] === 0.0) return;
    if (jp !== j) {
      const tmp = a[j]; a[j] = a[jp]; a[jp] = tmp;
    }
    if (j < m - 1) {
      const recp = 1.0 / a[j][j];
      for (let k = j + 1; k < m; k++) a[k][j] *= recp;
    }
    if (j < minMN - 1) {
      const aj = a[j];
      for (let ii = j + 1; ii < m; ii++) {
        const aii = a[ii];
        const aiiJ = aii[j];
        for (let jj = j + 1; jj < n; jj++) aii[jj] -= aiiJ * aj[jj];
      }
    }
  }
}

function copyMat(a) {
  const out = new Array(a.length);
  for (let i = 0; i < a.length; i++) out[i] = new Float64Array(a[i]);
  return out;
}

function benchLu(n, minSeconds) {
  const a = rngMat(n, n, rngNew(101010));
  let cycles = 1, elapsed = 0.0, lastLu = a;
  while (true) {
    const t0 = process.hrtime.bigint();
    for (let c = 0; c < cycles; c++) {
      const copy = copyMat(a);
      luFactor(copy);
      lastLu = copy;
    }
    elapsed = nowSec(t0);
    if (elapsed >= minSeconds) break;
    cycles *= 2;
  }
  if (!Number.isFinite(lastLu[0][0])) throw new Error("LU verification failed: non-finite pivot");
  return (2.0 / 3.0) * n * n * n * cycles / elapsed * 1e-6;
}

const minSeconds = 1.0;
const fftM = benchFft(1024, minSeconds);
const sorM = benchSor(100, minSeconds);
const mcM = benchMontecarlo(minSeconds);
const sparseM = benchSparse(1000, 5000, minSeconds);
const luM = benchLu(100, minSeconds);
const composite = (fftM + sorM + mcM + sparseM + luM) / 5.0;

console.log("SciMark 2.0 (Node.js)");
console.log(`Composite Score:       ${composite.toFixed(2)} MFLOPS`);
console.log(`FFT (1024):            ${fftM.toFixed(2)} MFLOPS`);
console.log(`SOR (100x100):         ${sorM.toFixed(2)} MFLOPS`);
console.log(`MonteCarlo:            ${mcM.toFixed(2)} MFLOPS`);
console.log(`Sparse matmult (1000): ${sparseM.toFixed(2)} MFLOPS`);
console.log(`LU (100x100):          ${luM.toFixed(2)} MFLOPS`);
