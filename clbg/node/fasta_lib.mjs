// Shared CLBG FASTA generator in Node.js: reference for clbg/fasta_lib.shiki.

export const IM = 139968;
export const IA = 3877;
export const IC = 29573;
export const LINE_LEN = 60;

export const ALU =
  "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGGGAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAATACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA";

export function makeCumulative(probs) {
  let cp = 0.0;
  return probs.map(([ch, p]) => {
    cp += p;
    return [ch, cp];
  });
}

export function repeatFasta(header, seq, n) {
  const seqLen = seq.length;
  const ext = seq.repeat(((LINE_LEN / seqLen) | 0) + 2);
  const lines = [header];
  let remaining = n;
  let pos = 0;
  while (remaining > 0) {
    const take = remaining < LINE_LEN ? remaining : LINE_LEN;
    lines.push(ext.slice(pos, pos + take));
    pos = (pos + take) % seqLen;
    remaining -= take;
  }
  return lines.join("\n") + "\n";
}

export function randomFasta(header, table, n, seed) {
  const lines = [header];
  let remaining = n;
  const last = table[table.length - 1][0];
  const tlen = table.length;
  while (remaining > 0) {
    const take = remaining < LINE_LEN ? remaining : LINE_LEN;
    let line = "";
    for (let i = 0; i < take; i++) {
      seed = (seed * IA + IC) % IM;
      const r = seed / IM;
      let chosen = last;
      for (let j = 0; j < tlen; j++) {
        if (r < table[j][1]) {
          chosen = table[j][0];
          break;
        }
      }
      line += chosen;
    }
    lines.push(line);
    remaining -= take;
  }
  return [lines.join("\n") + "\n", seed];
}

export function generateFasta(n) {
  const iub = makeCumulative([
    ["a", 0.27], ["c", 0.12], ["g", 0.12], ["t", 0.27],
    ["B", 0.02], ["D", 0.02], ["H", 0.02], ["K", 0.02],
    ["M", 0.02], ["N", 0.02], ["R", 0.02], ["S", 0.02],
    ["V", 0.02], ["W", 0.02], ["Y", 0.02],
  ]);
  const homosapiens = makeCumulative([
    ["a", 0.3029549426680],
    ["c", 0.1979883004921],
    ["g", 0.1975473066391],
    ["t", 0.3015094502008],
  ]);
  const s1 = repeatFasta(">ONE Homo sapiens alu", ALU, n * 2);
  const [s2, seed1] = randomFasta(">TWO IUB ambiguity codes", iub, n * 3, 42);
  const [s3] = randomFasta(">THREE Homo sapiens frequency", homosapiens, n * 5, seed1);
  return s1 + s2 + s3;
}
