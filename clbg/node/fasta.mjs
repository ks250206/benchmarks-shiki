#!/usr/bin/env node
import { generateFasta } from "./fasta_lib.mjs";

const n = 50000;
const t0 = process.hrtime.bigint();
const text = generateFasta(n);
const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
if (!text.startsWith(">ONE Homo sapiens alu\n")) throw new Error("bad header");
console.log(`fasta(N=${n}): bytes=${Buffer.byteLength(text, "utf8")}, elapsed=${elapsed.toFixed(4)} s`);
