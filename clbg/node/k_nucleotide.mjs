#!/usr/bin/env node
import { generateFasta } from "./fasta_lib.mjs";

function extractThree(fastaText) {
  let inThree = false;
  const parts = [];
  for (const line of fastaText.split("\n")) {
    if (line.startsWith(">THREE")) inThree = true;
    else if (line.startsWith(">")) inThree = false;
    else if (inThree && line.length > 0) parts.push(line.toUpperCase());
  }
  return parts.join("");
}

function countKmers(seq, k) {
  const n = seq.length;
  const counts = new Map();
  if (n < k) return counts;
  const end = n - k;
  for (let i = 0; i <= end; i++) {
    const key = seq.slice(i, i + k);
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return counts;
}

function printFrequencies(seq, k) {
  const counts = countKmers(seq, k);
  const total = seq.length - k + 1;
  const pairs = Array.from(counts.entries());
  pairs.sort((a, b) => (b[1] - a[1]) || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  for (const [mer, cnt] of pairs) {
    console.log(`${mer} ${((cnt * 100.0) / total).toFixed(3)}`);
  }
  console.log("");
}

const n = 25000;
const input = generateFasta(n);
const t0 = process.hrtime.bigint();
const seq = extractThree(input);
printFrequencies(seq, 1);
printFrequencies(seq, 2);

const targets = ["GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"];
for (const target of targets) {
  const counts = countKmers(seq, target.length);
  console.log(`${counts.get(target) || 0}\t${target}`);
}
const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
console.log(`k-nucleotide(N=${n}): elapsed=${elapsed.toFixed(4)} s`);
