// Node.js (V8) implementation of the exact same 5 benchmark kernels

let u8buf = new Uint8Array(0);
let f64buf = new Float64Array(0);
let u32buf = new Uint32Array(0);

function rotl32(x, r) {
  return ((x << r) | (x >>> (32 - r))) >>> 0;
}

export function bench_sieve(n) {
  const sz = n + 1;
  if (u8buf.length < sz) u8buf = new Uint8Array(sz);
  const is_comp = u8buf;
  is_comp.fill(0, 0, sz);

  for (let p = 2; p * p <= n; p++) {
    if (is_comp[p] === 0) {
      for (let m = p * p; m <= n; m += p) {
        is_comp[m] = 1;
      }
    }
  }
  let sum = 0;
  for (let i = 2; i <= n; i++) {
    if (is_comp[i] === 0) {
      sum += i;
    }
  }
  return BigInt(sum);
}

export function bench_matmul(n) {
  const nn = n * n;
  if (f64buf.length < nn * 3) f64buf = new Float64Array(nn * 3);
  const a = f64buf;
  const bOff = nn;
  const cOff = nn * 2;

  for (let i = 0; i < n; i++) {
    const row = i * n;
    for (let j = 0; j < n; j++) {
      a[row + j] = ((i * 131 + j * 17) & 255) * 0.00390625;
      a[bOff + row + j] = ((i * 19 + j * 97) & 255) * 0.00390625;
      a[cOff + row + j] = 0.0;
    }
  }
  for (let i = 0; i < n; i++) {
    const irow = i * n;
    const cirow = cOff + irow;
    for (let k = 0; k < n; k++) {
      const aik = a[irow + k];
      const bkrow = bOff + k * n;
      for (let j = 0; j < n; j++) {
        a[cirow + j] += aik * a[bkrow + j];
      }
    }
  }
  let acc = 0.0;
  for (let idx = 0; idx < nn; idx++) {
    acc += a[cOff + idx];
  }
  return BigInt(Math.trunc(acc * 65536.0));
}

function qsort_u32(arr, lo, hi) {
  while (lo < hi) {
    const mid = lo + ((hi - lo) >> 1);
    if (arr[mid] < arr[lo]) { const t = arr[lo]; arr[lo] = arr[mid]; arr[mid] = t; }
    if (arr[hi] < arr[lo])  { const t = arr[lo]; arr[lo] = arr[hi];  arr[hi] = t; }
    if (arr[hi] < arr[mid]) { const t = arr[mid]; arr[mid] = arr[hi]; arr[hi] = t; }
    const pivot = arr[mid];
    let i = lo;
    let j = hi;
    while (true) {
      while (arr[i] < pivot) i++;
      while (arr[j] > pivot) j--;
      if (i >= j) break;
      const t = arr[i]; arr[i] = arr[j]; arr[j] = t;
      i++;
      j--;
    }
    if (j - lo < hi - j) {
      if (lo < j) qsort_u32(arr, lo, j);
      lo = j + 1;
    } else {
      if (j + 1 < hi) qsort_u32(arr, j + 1, hi);
      hi = j;
    }
  }
}

export function bench_quicksort(n) {
  if (u32buf.length < n) u32buf = new Uint32Array(n);
  const arr = u32buf;
  let state = 0x12345678;
  for (let i = 0; i < n; i++) {
    state = (state ^ (state << 13)) >>> 0;
    state = (state ^ (state >>> 17)) >>> 0;
    state = (state ^ (state << 5)) >>> 0;
    arr[i] = state;
  }
  if (n > 1) qsort_u32(arr, 0, n - 1);

  let h = 2166136261 >>> 0;
  for (let i = 0; i < n; i++) {
    if (i > 0 && arr[i - 1] > arr[i]) return 0n;
    h = Math.imul((h ^ arr[i]) >>> 0, 16777619) >>> 0;
  }
  return BigInt(h);
}

function solve_nqueens(all_mask, cols, d1, d2) {
  if (cols === all_mask) return 1;
  let count = 0;
  let avail = (all_mask & ~(cols | d1 | d2)) >>> 0;
  while (avail !== 0) {
    const bit = (avail & (-avail)) >>> 0;
    avail = (avail & (avail - 1)) >>> 0;
    count += solve_nqueens(all_mask, (cols | bit) >>> 0, ((d1 | bit) << 1) >>> 0, ((d2 | bit) >>> 1));
  }
  return count;
}

export function bench_nqueens(n) {
  const all_mask = ((1 << n) - 1) >>> 0;
  return BigInt(solve_nqueens(all_mask, 0, 0, 0));
}

const INIT = new Uint32Array([
  0x61707865, 0x3320646e, 0x79622d32, 0x6b206574,
  0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c,
  0x13121110, 0x17161514, 0x1b1a1918, 0x1f1e1d1c,
  0x00000000, 0x09000000, 0x4a000000, 0x00000000,
]);

export function bench_chacha20(n_blocks) {
  const i0 = INIT[0], i1 = INIT[1], i2 = INIT[2], i3 = INIT[3];
  const i4 = INIT[4], i5 = INIT[5], i6 = INIT[6], i7 = INIT[7];
  const i8 = INIT[8], i9 = INIT[9], i10 = INIT[10], i11 = INIT[11];
  const i13 = INIT[13], i14 = INIT[14], i15 = INIT[15];
  let acc = 0;
  for (let blk = 0; blk < n_blocks; blk++) {
    let x0 = i0, x1 = i1, x2 = i2, x3 = i3;
    let x4 = i4, x5 = i5, x6 = i6, x7 = i7;
    let x8 = i8, x9 = i9, x10 = i10, x11 = i11;
    let x12 = blk | 0, x13 = i13, x14 = i14, x15 = i15;

    for (let r = 0; r < 10; r++) {
      // Col 0
      x0 = (x0 + x4) | 0; x12 ^= x0; x12 = (x12 << 16) | (x12 >>> 16);
      x8 = (x8 + x12) | 0; x4 ^= x8; x4 = (x4 << 12) | (x4 >>> 20);
      x0 = (x0 + x4) | 0; x12 ^= x0; x12 = (x12 << 8) | (x12 >>> 24);
      x8 = (x8 + x12) | 0; x4 ^= x8; x4 = (x4 << 7) | (x4 >>> 25);
      // Col 1
      x1 = (x1 + x5) | 0; x13 ^= x1; x13 = (x13 << 16) | (x13 >>> 16);
      x9 = (x9 + x13) | 0; x5 ^= x9; x5 = (x5 << 12) | (x5 >>> 20);
      x1 = (x1 + x5) | 0; x13 ^= x1; x13 = (x13 << 8) | (x13 >>> 24);
      x9 = (x9 + x13) | 0; x5 ^= x9; x5 = (x5 << 7) | (x5 >>> 25);
      // Col 2
      x2 = (x2 + x6) | 0; x14 ^= x2; x14 = (x14 << 16) | (x14 >>> 16);
      x10 = (x10 + x14) | 0; x6 ^= x10; x6 = (x6 << 12) | (x6 >>> 20);
      x2 = (x2 + x6) | 0; x14 ^= x2; x14 = (x14 << 8) | (x14 >>> 24);
      x10 = (x10 + x14) | 0; x6 ^= x10; x6 = (x6 << 7) | (x6 >>> 25);
      // Col 3
      x3 = (x3 + x7) | 0; x15 ^= x3; x15 = (x15 << 16) | (x15 >>> 16);
      x11 = (x11 + x15) | 0; x7 ^= x11; x7 = (x7 << 12) | (x7 >>> 20);
      x3 = (x3 + x7) | 0; x15 ^= x3; x15 = (x15 << 8) | (x15 >>> 24);
      x11 = (x11 + x15) | 0; x7 ^= x11; x7 = (x7 << 7) | (x7 >>> 25);
      // Diag 0
      x0 = (x0 + x5) | 0; x15 ^= x0; x15 = (x15 << 16) | (x15 >>> 16);
      x10 = (x10 + x15) | 0; x5 ^= x10; x5 = (x5 << 12) | (x5 >>> 20);
      x0 = (x0 + x5) | 0; x15 ^= x0; x15 = (x15 << 8) | (x15 >>> 24);
      x10 = (x10 + x15) | 0; x5 ^= x10; x5 = (x5 << 7) | (x5 >>> 25);
      // Diag 1
      x1 = (x1 + x6) | 0; x12 ^= x1; x12 = (x12 << 16) | (x12 >>> 16);
      x11 = (x11 + x12) | 0; x6 ^= x11; x6 = (x6 << 12) | (x6 >>> 20);
      x1 = (x1 + x6) | 0; x12 ^= x1; x12 = (x12 << 8) | (x12 >>> 24);
      x11 = (x11 + x12) | 0; x6 ^= x11; x6 = (x6 << 7) | (x6 >>> 25);
      // Diag 2
      x2 = (x2 + x7) | 0; x13 ^= x2; x13 = (x13 << 16) | (x13 >>> 16);
      x8 = (x8 + x13) | 0; x7 ^= x8; x7 = (x7 << 12) | (x7 >>> 20);
      x2 = (x2 + x7) | 0; x13 ^= x2; x13 = (x13 << 8) | (x13 >>> 24);
      x8 = (x8 + x13) | 0; x7 ^= x8; x7 = (x7 << 7) | (x7 >>> 25);
      // Diag 3
      x3 = (x3 + x4) | 0; x14 ^= x3; x14 = (x14 << 16) | (x14 >>> 16);
      x9 = (x9 + x14) | 0; x4 ^= x9; x4 = (x4 << 12) | (x4 >>> 20);
      x3 = (x3 + x4) | 0; x14 ^= x3; x14 = (x14 << 8) | (x14 >>> 24);
      x9 = (x9 + x14) | 0; x4 ^= x9; x4 = (x4 << 7) | (x4 >>> 25);
    }

    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x0 + i0) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x1 + i1) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x2 + i2) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x3 + i3) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x4 + i4) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x5 + i5) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x6 + i6) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x7 + i7) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x8 + i8) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x9 + i9) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x10 + i10) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x11 + i11) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x12 + blk) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x13 + i13) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x14 + i14) | 0)) + 0x9e3779b9) | 0;
    acc = ((((acc << 5) | (acc >>> 27)) ^ ((x15 + i15) | 0)) + 0x9e3779b9) | 0;
  }
  return BigInt(acc >>> 0);
}

// CLI mode: node bench.mjs <bench> <n> <warmup> <runs>
if (process.argv[1] && process.argv[1].endsWith('bench.mjs') && process.argv.length >= 6) {
  const bench = process.argv[2];
  const n = parseInt(process.argv[3], 10);
  const warmup = parseInt(process.argv[4], 10);
  const runs = parseInt(process.argv[5], 10);
  const fns = { sieve: bench_sieve, matmul: bench_matmul, quicksort: bench_quicksort, nqueens: bench_nqueens, chacha20: bench_chacha20 };
  const fn = fns[bench];
  if (!fn) {
    console.error(`unknown bench: ${bench}`);
    process.exit(2);
  }
  for (let w = 0; w < warmup; w++) fn(n);
  const times = [];
  let checksum = 0n;
  for (let r = 0; r < runs; r++) {
    const t0 = process.hrtime.bigint();
    checksum = fn(n);
    const t1 = process.hrtime.bigint();
    times.push((t1 - t0).toString());
  }
  console.log(`${checksum} ${times.join(' ')}`);
}
