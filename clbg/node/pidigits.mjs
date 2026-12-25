#!/usr/bin/env node
// CLBG pidigits (Gibbons' unbounded spigot) in Node.js using built-in BigInt.

function pidigits(count) {
  let q = 1n, r = 0n, t = 1n, k = 1n, n = 3n, l = 3n;
  const digits = new Array(count);
  let produced = 0;
  while (produced < count) {
    if (4n * q + r - t < n * t) {
      digits[produced++] = Number(n);
      const nr = 10n * (r - n * t);
      n = (10n * (3n * q + r)) / t - 10n * n;
      q = q * 10n;
      r = nr;
    } else {
      const nr = (2n * q + r) * l;
      const nn = (q * 7n * k + 2n + r * l) / (t * l);
      q = q * k;
      t = t * l;
      l = l + 2n;
      k = k + 1n;
      n = nn;
      r = nr;
    }
  }
  return digits.join("");
}

const n = 10000;
const t0 = process.hrtime.bigint();
const digits = pidigits(n);
const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
const prefix = digits.slice(0, 10);
if (prefix !== "3141592653") throw new Error(`bad prefix: ${prefix}`);
console.log(`pidigits(${n}): first10=${prefix} ... last20=${digits.slice(n - 20)}`);
console.log(`elapsed: ${elapsed.toFixed(4)} s`);
