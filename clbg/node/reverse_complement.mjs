#!/usr/bin/env node
import { generateFasta } from "./fasta_lib.mjs";

function makeComplementTable() {
  const tbl = new Uint8Array(256);
  for (let i = 0; i < 256; i++) tbl[i] = i;
  const pairs = [
    [65, 84], [97, 84], [84, 65], [116, 65], [85, 65], [117, 65],
    [67, 71], [99, 71], [71, 67], [103, 67], [77, 75], [109, 75],
    [75, 77], [107, 77], [82, 89], [114, 89], [89, 82], [121, 82],
    [87, 87], [119, 87], [83, 83], [115, 83], [86, 66], [118, 66],
    [66, 86], [98, 86], [72, 68], [104, 68], [68, 72], [100, 72],
    [78, 78], [110, 78],
  ];
  for (const [f, t] of pairs) tbl[f] = t;
  return tbl;
}

function reverseComplementSeq(chunks, tbl) {
  const raw = Buffer.concat(chunks);
  const n = raw.length;
  const lines = [];
  let pos = n;
  const line = Buffer.allocUnsafe(60);
  while (pos > 0) {
    const take = pos >= 60 ? 60 : pos;
    for (let j = 0; j < take; j++) {
      pos--;
      line[j] = tbl[raw[pos]];
    }
    lines.push(line.toString("ascii", 0, take));
  }
  return lines.join("\n");
}

function reverseComplement(fastaText) {
  const tbl = makeComplementTable();
  const lines = fastaText.split("\n");
  const out = [];
  let curHeader = "";
  let seqChunks = [];
  for (const line of lines) {
    if (line.startsWith(">")) {
      if (curHeader.length > 0) {
        out.push(curHeader);
        out.push(reverseComplementSeq(seqChunks, tbl));
        seqChunks = [];
      }
      curHeader = line;
    } else if (line.length > 0) {
      seqChunks.push(Buffer.from(line, "ascii"));
    }
  }
  if (curHeader.length > 0) {
    out.push(curHeader);
    out.push(reverseComplementSeq(seqChunks, tbl));
  }
  return out.join("\n") + "\n";
}

const n = 50000;
const sample = reverseComplement(">TEST\nACGTacgt\n");
if (sample !== ">TEST\nACGTACGT\n") throw new Error(`sample failed: ${sample}`);

const input = generateFasta(n);
const t0 = process.hrtime.bigint();
const output = reverseComplement(input);
const elapsed = Number(process.hrtime.bigint() - t0) / 1e9;
console.log(`reverse-complement(N=${n}): bytes=${Buffer.byteLength(output, "utf8")}, elapsed=${elapsed.toFixed(4)} s`);
