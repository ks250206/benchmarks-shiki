#!/usr/bin/env node
// One Billion Row Challenge (1BRC): Node.js reference for 1brc/onebrc.shiki.
//
//   - Streams the file through a 1 MiB read buffer.
//   - Parses temperatures directly into integer tenths (e.g. "-12.3" -> -123).
//   - Aggregates min / mean / max per station, then prints stations in UTF-8 byte order.
//
// Usage: onebrc.mjs [path] [--full]   (path defaults to measurements.txt)

import fs from "node:fs";
import { argv, hrtime } from "node:process";

function formatTenths(tenths) {
  const sign = tenths < 0 ? "-" : "";
  const absV = tenths < 0 ? -tenths : tenths;
  return `${sign}${Math.floor(absV / 10)}.${absV % 10}`;
}

function roundHalfAway(x) {
  const ax = Math.abs(x);
  let r = Math.floor(ax);
  if (ax - r >= 0.5) r += 1;
  return x < 0 ? -r : r;
}

function formatMean(total, count) {
  const r = roundHalfAway(total / count);
  if (r === 0 && total < 0) return "-0.0";
  return (r / 10.0).toFixed(1);
}

function parseTempTenths(buf, start, end) {
  let i = start;
  let neg = false;
  if (buf[i] === 45) {
    // '-'
    neg = true;
    i++;
  }
  let val = 0;
  for (; i < end; i++) {
    const b = buf[i];
    if (b >= 48 && b <= 57) {
      val = val * 10 + (b - 48);
    }
  }
  return neg ? -val : val;
}

function aggregate(path) {
  const fd = fs.openSync(path, "r");
  const chunkSize = 1 << 20;
  const buf = Buffer.allocUnsafe(chunkSize + 256);
  const stats = new Map();
  let rows = 0;
  let leftover = 0;

  try {
    for (;;) {
      const n = fs.readSync(fd, buf, leftover, chunkSize, null);
      if (n === 0) break;
      const totalLen = leftover + n;
      let lineStart = 0;
      for (let i = 0; i < totalLen; i++) {
        if (buf[i] === 10) {
          // '\n'
          let lineEnd = i;
          if (lineEnd > lineStart && buf[lineEnd - 1] === 13) lineEnd--;
          // Find last ';'
          let semi = lineEnd - 1;
          while (semi >= lineStart && buf[semi] !== 59) semi--;
          if (semi > lineStart) {
            const name = buf.toString("utf8", lineStart, semi);
            const t = parseTempTenths(buf, semi + 1, lineEnd);
            const st = stats.get(name);
            if (st === undefined) {
              stats.set(name, [t, t, t, 1]);
            } else {
              if (t < st[0]) st[0] = t;
              if (t > st[1]) st[1] = t;
              st[2] += t;
              st[3] += 1;
            }
            rows++;
          }
          lineStart = i + 1;
        }
      }
      leftover = totalLen - lineStart;
      if (leftover > 0) {
        buf.copy(buf, 0, lineStart, totalLen);
      }
    }
    if (leftover > 0) {
      let lineEnd = leftover;
      if (buf[lineEnd - 1] === 13) lineEnd--;
      let semi = lineEnd - 1;
      while (semi >= 0 && buf[semi] !== 59) semi--;
      if (semi > 0) {
        const name = buf.toString("utf8", 0, semi);
        const t = parseTempTenths(buf, semi + 1, lineEnd);
        const st = stats.get(name);
        if (st === undefined) {
          stats.set(name, [t, t, t, 1]);
        } else {
          if (t < st[0]) st[0] = t;
          if (t > st[1]) st[1] = t;
          st[2] += t;
          st[3] += 1;
        }
        rows++;
      }
    }
  } finally {
    fs.closeSync(fd);
  }
  return { stats, rows };
}

function main() {
  const args = argv.slice(2);
  const path = args.length > 0 ? args[0] : "measurements.txt";
  const printAll = args.length > 1 && args[1] === "--full";

  const start = hrtime.bigint();
  const { stats, rows } = aggregate(path);
  const elapsed = Number(hrtime.bigint() - start) / 1.0e9;

  const entries = Array.from(stats.entries()).map(([name, st]) => ({
    name,
    raw: Buffer.from(name, "utf8"),
    st,
  }));
  entries.sort((a, b) => Buffer.compare(a.raw, b.raw));

  const parts = entries.map(({ name, st }) => {
    const [mn, mx, total, count] = st;
    return `${name}=${formatTenths(mn)}/${formatMean(total, count)}/${formatTenths(mx)}`;
  });

  if (printAll) {
    console.log("{" + parts.join(", ") + "}");
  } else {
    console.log("{" + parts.slice(0, 5).join(", ") + `, ...} (${parts.length} stations)`);
  }
  const rate = elapsed > 0.0 ? rows / elapsed : 0.0;
  console.log(`1BRC: ${rows} rows in ${elapsed.toFixed(3)} s (${rate.toFixed(0)} rows/s)`);
}

main();
