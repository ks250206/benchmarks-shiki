#!/usr/bin/env node
import { generateFasta } from "./fasta_lib.mjs";

const n = 25000;
const inputText = generateFasta(n);
const t0 = process.hrtime.bigint();

const initialLen = inputText.length;
const seq = inputText.replace(/>[^\n]*\n|\n/g, "");
const codeLen = seq.length;

const variants = [
  "agggtaaa|tttaccct",
  "[cgt]gggtaaa|tttaccc[acg]",
  "a[act]ggtaaa|tttacc[agt]t",
  "ag[act]gtaaa|tttac[agt]ct",
  "agg[act]taaa|ttta[agt]cct",
  "aggg[acg]aaa|ttt[cgt]ccct",
  "agggt[cgt]aa|tt[acg]accct",
  "agggta[cgt]a|t[acg]taccct",
  "agggtaa[cgt]|[acg]ttaccct",
];
for (const pat of variants) {
  const re = new RegExp(pat, "g");
  const matches = seq.match(re);
  console.log(`${pat} ${matches ? matches.length : 0}`);
}

const subs = [
  [/tHa[Nt]/g, "<4>"],
  [/aND|caN|Ha[DS]|WaS/g, "<3>"],
  [/a[NSt]|BY/g, "<2>"],
  [/<[^>]*>/g, "|"],
  [/\|[^|][^|]*\|/g, "-"],
];
let transformed = seq;
for (const [re, repl] of subs) {
  transformed = transformed.replace(re, repl);
}

const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
console.log("");
console.log(initialLen);
console.log(codeLen);
console.log(transformed.length);
console.log(`regex-redux(N=${n}): elapsed=${elapsed.toFixed(4)} s`);
