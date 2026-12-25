#!/usr/bin/env node
// Pure compute microbenchmarks in Node.js: reference for wasm/wasm_micro.shiki.

function collatzSum(limit) {
  let total = 0;
  for (let start = 1; start <= limit; start++) {
    let n = start;
    let steps = 0;
    while (n > 1) {
      if ((n % 2) === 0) {
        n = n / 2;
      } else {
        n = 3 * n + 1;
      }
      steps++;
    }
    total += steps;
  }
  return total;
}

function tak(x, y, z) {
  if (y < x) {
    return tak(tak(x - 1, y, z), tak(y - 1, z, x), tak(z - 1, x, y));
  }
  return z;
}

function heat1d(n, steps) {
  const a = new Float64Array(n);
  const b = new Float64Array(n);
  a[(n / 2) | 0] = 1000.0;
  for (let s = 0; s < steps; s++) {
    for (let i = 1; i < n - 1; i++) {
      b[i] = 0.25 * a[i - 1] + 0.5 * a[i] + 0.25 * a[i + 1];
    }
    for (let i = 1; i < n - 1; i++) {
      a[i] = 0.25 * b[i - 1] + 0.5 * b[i] + 0.25 * b[i + 1];
    }
  }
  return a[(n / 2) | 0];
}

function sieveCount(limit) {
  const isPrime = new Uint8Array(limit + 1);
  isPrime.fill(1);
  isPrime[0] = 0;
  isPrime[1] = 0;
  for (let p = 2; p * p <= limit; p++) {
    if (isPrime[p]) {
      for (let m = p * p; m <= limit; m += p) {
        isPrime[m] = 0;
      }
    }
  }
  let count = 0;
  for (let i = 2; i <= limit; i++) {
    if (isPrime[i]) count++;
  }
  return count;
}

const c = collatzSum(200000);
const t = tak(24, 16, 8);
const h = heat1d(1000, 1000);
const s = sieveCount(2000000);

if (t !== 9) throw new Error("t == 9");
if (s !== 148933) throw new Error("s == 148933");
console.log(`collatz_sum(200k)=${c}`);
console.log(`tak(24,16,8)=${t}`);
console.log(`heat_1d(1000,1000)=${h.toFixed(6)}`);
console.log(`sieve_count(2M)=${s}`);
