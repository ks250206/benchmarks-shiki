#!/usr/bin/env node
// H2Oai db-benchmark subset: Node.js reference for db-benchmark/db_benchmark.shiki.
//
//   - Q1: Low-cardinality GroupBy sum (id1: 100 groups)
//   - Q2: Low-cardinality GroupBy mean on nullable F64 column (id2: 100 groups, ~5% nulls)
//   - Q3: High-cardinality GroupBy sum / mean / count (id3: N/100 groups)
//   - Q4: GroupBy max + descending sort
//   - J1: Inner join with 100-row dimension table
//   - J2: Left join with partial-match dimension table (produces nulls)
//   - F1: Filter + group_mean pipeline
//
// Standard library only (zero npm dependencies).

import { hrtime } from "node:process";

const N_ROWS = 1000000;
const MASK31 = 2147483647;
const JOIN_CELLS = 1048576;

const STRING = "String";
const INT = "Int";
const F64 = "F64";

const SUM = "sum";
const COUNT = "count";
const MIN = "min";
const MAX = "max";
const MEAN = "mean";

class Column {
  constructor(name, dtype, values, nullable = false) {
    this.name = name;
    this.dtype = dtype;
    this.values = values;
    this.nullable = nullable;
  }
}

class DataFrame {
  constructor(columns, rows) {
    this.columns = columns;
    this.rows = rows;
  }

  column(name) {
    for (let i = 0; i < this.columns.length; i++) {
      if (this.columns[i].name === name) return this.columns[i];
    }
    throw new Error("unknown column: " + name);
  }

  intValues(name) {
    const c = this.column(name);
    if (c.dtype !== INT) throw new Error("expected Int column: " + name);
    const out = new Array(c.values.length);
    for (let i = 0; i < c.values.length; i++) {
      const v = c.values[i];
      if (v === null) throw new Error("null in column: " + name);
      out[i] = v;
    }
    return out;
  }
}

function trustedFrame(columns) {
  if (columns.length === 0 || columns.length > 64) {
    throw new Error("expected 1..64 columns");
  }
  const n = columns[0].values.length;
  const seen = new Set();
  for (let i = 0; i < columns.length; i++) {
    const c = columns[i];
    if (c.values.length !== n) throw new Error("column length mismatch: " + c.name);
    if (seen.has(c.name)) throw new Error("duplicate column: " + c.name);
    seen.add(c.name);
  }
  return new DataFrame(columns, n);
}

function frame(columns) {
  for (let i = 0; i < columns.length; i++) {
    const c = columns[i];
    const vals = c.values;
    if (!c.nullable) {
      for (let j = 0; j < vals.length; j++) {
        if (vals[j] === null) throw new Error("null in required column: " + c.name);
      }
    }
    if (c.dtype === F64) {
      for (let j = 0; j < vals.length; j++) {
        const v = vals[j];
        if (v !== null && !Number.isFinite(v)) throw new Error("non-finite value: " + c.name);
      }
    }
  }
  return trustedFrame(columns);
}

function gather(c, indices) {
  const vals = c.values;
  const n = indices.length;
  const out = new Array(n);
  for (let i = 0; i < n; i++) out[i] = vals[indices[i]];
  return new Column(c.name, c.dtype, out, c.nullable);
}

function outerGather(c, indices) {
  const vals = c.values;
  const n = indices.length;
  const out = new Array(n);
  for (let i = 0; i < n; i++) {
    const idx = indices[i];
    out[i] = idx >= 0 ? vals[idx] : null;
  }
  return new Column(c.name, c.dtype, out, true);
}

function filterRows(df, mask) {
  if (mask.length !== df.rows) throw new Error("filter length mismatch");
  const indices = [];
  for (let i = 0; i < mask.length; i++) {
    if (mask[i]) indices.push(i);
  }
  return trustedFrame(df.columns.map((c) => gather(c, indices)));
}

function stringKey(df, name) {
  const c = df.column(name);
  if (c.dtype !== STRING) throw new Error("expected String key");
  return c;
}

function join(left, right, key, outer) {
  const lc = stringKey(left, key);
  const rc = stringKey(right, key);
  const width = left.columns.length + right.columns.length - 1;
  if (width > 64) throw new Error("too many joined columns");
  const leftNames = new Set(left.columns.map((c) => c.name));
  for (const c of right.columns) {
    if (c.name !== key && leftNames.has(c.name)) {
      throw new Error("duplicate column: " + c.name);
    }
  }
  const index = new Map();
  const rvals = rc.values;
  for (let j = 0; j < rvals.length; j++) {
    const k = rvals[j];
    if (k !== null) {
      let arr = index.get(k);
      if (arr === undefined) {
        arr = [j];
        index.set(k, arr);
      } else {
        arr.push(j);
      }
    }
  }
  const noMatch = outer ? [-1] : [];
  const lvals = lc.values;
  const limit = Math.max(left.rows + right.rows, Math.floor(JOIN_CELLS / width));
  let n = 0;
  for (let i = 0; i < lvals.length; i++) {
    const matches = index.get(lvals[i]) ?? noMatch;
    n += matches.length;
    if (n > limit) throw new Error(`join exceeds ${limit} rows`);
  }
  const li = new Int32Array(n);
  const ri = new Int32Array(n);
  let pos = 0;
  for (let i = 0; i < lvals.length; i++) {
    const matches = index.get(lvals[i]) ?? noMatch;
    for (let m = 0; m < matches.length; m++) {
      li[pos] = i;
      ri[pos] = matches[m];
      pos++;
    }
  }
  const out = left.columns.map((c) => gather(c, li));
  for (const c of right.columns) {
    if (c.name !== key) {
      out.push(outer ? outerGather(c, ri) : gather(c, ri));
    }
  }
  return trustedFrame(out);
}

function innerJoin(left, right, key) {
  return join(left, right, key, false);
}

function leftJoin(left, right, key) {
  return join(left, right, key, true);
}

function sortBy(df, name, descending) {
  const vals = df.column(name).values;
  const present = [];
  const nulls = [];
  for (let i = 0; i < vals.length; i++) {
    if (vals[i] === null) nulls.push(i);
    else present.push(i);
  }
  present.sort((a, b) => {
    const va = vals[a];
    const vb = vals[b];
    if (va < vb) return descending ? 1 : -1;
    if (va > vb) return descending ? -1 : 1;
    return 0;
  });
  const ids = present.concat(nulls);
  return trustedFrame(df.columns.map((c) => gather(c, ids)));
}

function groupBy(df, key) {
  const c = stringKey(df, key);
  const vals = c.values;
  const n = vals.length;
  const index = new Map();
  const firstVals = [];
  const buckets = new Int32Array(n);
  for (let i = 0; i < n; i++) {
    const k = vals[i];
    if (k === null) {
      buckets[i] = -1;
      continue;
    }
    let b = index.get(k);
    if (b === undefined) {
      b = firstVals.length;
      index.set(k, b);
      firstVals.push(k);
    }
    buckets[i] = b;
  }
  return {
    source: df,
    key: new Column(key, STRING, firstVals, false),
    buckets,
    size: firstVals.length,
  };
}

function aggregateColumn(g, name, op) {
  const c = g.source.column(name);
  if (c.dtype !== INT && c.dtype !== F64) throw new Error("expected Int or F64 measure");
  const vals = c.values;
  const buckets = g.buckets;
  const nRows = vals.length;
  const size = g.size;

  if (op === COUNT) {
    const counts = new Array(size).fill(0);
    for (let i = 0; i < nRows; i++) {
      const j = buckets[i];
      if (j >= 0 && vals[i] !== null) counts[j]++;
    }
    return new Column(name, INT, counts, false);
  }

  const acc = new Array(size).fill(null);
  if (op === MEAN) {
    const counts = new Int32Array(size);
    for (let i = 0; i < nRows; i++) {
      const j = buckets[i];
      const v = vals[i];
      if (j < 0 || v === null) continue;
      const n = counts[j] + 1;
      counts[j] = n;
      let old = acc[j];
      if (old === null) old = v;
      if ((v < 0.0) !== (old < 0.0)) {
        acc[j] = old * (1.0 - 1.0 / n) + v / n;
      } else {
        acc[j] = old + (v - old) / n;
      }
    }
    return new Column(name, F64, acc, true);
  }

  for (let i = 0; i < nRows; i++) {
    const j = buckets[i];
    const v = vals[i];
    if (j < 0 || v === null) continue;
    const old = acc[j];
    if (op === SUM) {
      acc[j] = (old === null ? 0 : old) + v;
    } else if (old === null || (op === MAX && v > old) || (op === MIN && v < old)) {
      acc[j] = v;
    }
  }
  return new Column(name, c.dtype, acc, true);
}

function aggregate(g, name, op) {
  return frame([g.key, aggregateColumn(g, name, op)]);
}

function groupMean(df, key, measure) {
  return aggregate(groupBy(df, key), measure, MEAN);
}

function lcg(state) {
  return (Math.imul(state, 1103515245) + 12345) & MASK31;
}

function buildFactTable(n) {
  let s = 42;
  const id1 = new Array(n);
  const id2 = new Array(n);
  const id3 = new Array(n);
  const v1 = new Array(n);
  const v3 = new Array(n);
  const highCard = Math.max(1, Math.floor(n / 100));
  for (let i = 0; i < n; i++) {
    s = lcg(s);
    id1[i] = "id" + (s % 100);
    s = lcg(s);
    id2[i] = "id" + (s % 100);
    s = lcg(s);
    id3[i] = "id" + (s % highCard);
    s = lcg(s);
    v1[i] = (s % 5) + 1;
    s = lcg(s);
    if (i % 20 === 0) {
      v3[i] = null;
    } else {
      v3[i] = (s % 10000) / 100.0;
    }
  }
  return frame([
    new Column("id1", STRING, id1, false),
    new Column("id2", STRING, id2, false),
    new Column("id3", STRING, id3, false),
    new Column("v1", INT, v1, false),
    new Column("v3", F64, v3, true),
  ]);
}

function buildDimTable(keyCol, count, valCol) {
  const keys = new Array(count);
  const vals = new Array(count);
  for (let i = 0; i < count; i++) {
    keys[i] = "id" + i;
    vals[i] = i * 1.5 + 0.5;
  }
  return frame([
    new Column(keyCol, STRING, keys, false),
    new Column(valCol, F64, vals, false),
  ]);
}

function msSince(start) {
  return (Number(hrtime.bigint() - start) / 1.0e6).toFixed(2);
}

function main() {
  console.log(`H2Oai db-benchmark Subset (Node.js, N=${N_ROWS} rows)`);

  const tGen = hrtime.bigint();
  const df = buildFactTable(N_ROWS);
  const dimSmall = buildDimTable("id1", 100, "w1");
  const dimHalf = buildDimTable("id2", 50, "w2");
  console.log(`data generation: ${msSince(tGen)} ms (rows=${df.rows})`);

  const t1 = hrtime.bigint();
  const g1 = groupBy(df, "id1");
  const q1 = aggregate(g1, "v1", SUM);
  const q1Ms = msSince(t1);
  if (q1.rows !== 100) throw new Error("Q1 failed");
  console.log(`Q1 groupby(id1) sum(v1):                  ${q1Ms} ms (groups=${q1.rows})`);

  const t2 = hrtime.bigint();
  const g2 = groupBy(df, "id2");
  const q2 = aggregate(g2, "v3", MEAN);
  const q2Ms = msSince(t2);
  if (q2.rows !== 100) throw new Error("Q2 failed");
  console.log(`Q2 groupby(id2) mean(v3, nullable):       ${q2Ms} ms (groups=${q2.rows})`);

  const t3 = hrtime.bigint();
  const g3 = groupBy(df, "id3");
  const q3Sum = aggregate(g3, "v1", SUM);
  const q3Mean = aggregate(g3, "v3", MEAN);
  const q3Cnt = aggregate(g3, "v1", COUNT);
  const q3Ms = msSince(t3);
  if (q3Sum.rows !== q3Mean.rows || q3Sum.rows !== q3Cnt.rows) throw new Error("Q3 failed");
  console.log(`Q3 groupby(id3, high-card) sum/mean/cnt:  ${q3Ms} ms (groups=${q3Sum.rows})`);

  const t4 = hrtime.bigint();
  const q4Max = aggregate(g1, "v3", MAX);
  const q4Sorted = sortBy(q4Max, "v3", true);
  const q4Ms = msSince(t4);
  if (q4Sorted.rows !== 100) throw new Error("Q4 failed");
  console.log(`Q4 groupby(id1) max(v3) + sort_by desc:   ${q4Ms} ms`);

  const t5 = hrtime.bigint();
  const j1 = innerJoin(df, dimSmall, "id1");
  const j1Ms = msSince(t5);
  if (j1.rows !== N_ROWS) throw new Error("J1 failed");
  console.log(`J1 inner_join(1M x 100 on id1):           ${j1Ms} ms (rows=${j1.rows})`);

  const t6 = hrtime.bigint();
  const j2 = leftJoin(df, dimHalf, "id2");
  const j2Ms = msSince(t6);
  if (j2.rows !== N_ROWS) throw new Error("J2 failed");
  console.log(`J2 left_join(1M x 50 on id2):             ${j2Ms} ms (rows=${j2.rows})`);

  const t7 = hrtime.bigint();
  const v1Vals = df.intValues("v1");
  const mask = new Uint8Array(N_ROWS);
  for (let i = 0; i < N_ROWS; i++) mask[i] = v1Vals[i] >= 3 ? 1 : 0;
  const filtered = filterRows(df, mask);
  const f1 = groupMean(filtered, "id1", "v3");
  const f1Ms = msSince(t7);
  if (f1.rows !== 100) throw new Error("F1 failed");
  console.log(`F1 filter(v1>=3) + group_mean(id1, v3):   ${f1Ms} ms (kept=${filtered.rows})`);
}

main();
