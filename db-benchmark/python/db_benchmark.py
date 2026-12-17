#!/usr/bin/env python3
"""H2Oai db-benchmark subset: the Python reference for db-benchmark/db_benchmark.shiki.

  - Q1: Low-cardinality GroupBy sum (id1: 100 groups)
  - Q2: Low-cardinality GroupBy mean on nullable F64 column (id2: 100 groups, ~5% nulls)
  - Q3: High-cardinality GroupBy sum / mean / count (id3: N/100 groups)
  - Q4: GroupBy max + descending sort
  - J1: Inner join with 100-row dimension table
  - J2: Left join with partial-match dimension table (produces nulls)
  - F1: Filter + group_mean pipeline

A small column store built from lists and dicts (None marks a missing value)
stands in for std.data: groups appear in first-seen order and skip missing keys
and values, count is the number of present values, the mean of an all-missing
group is None, sort_by is stable and puts nulls last, and joins return every
matching right row (in right order) for each left row, followed by the right
table's non-key columns. Joins and filters materialise every column. Data,
sizes and timed regions mirror the Shiki program. Standard library only; runs
on CPython 3.9+ and PyPy 3.9.
"""

from __future__ import annotations

import math
import sys
import time

N_ROWS = 100000
MASK31 = 2147483647
MAX_CELLS = 1048576

STRING = "String"
INT = "Int"
F64 = "F64"


class DataError(Exception):
    pass


class Column:
    __slots__ = ("name", "dtype", "nullable", "values")

    def __init__(self, name: str, dtype: str, values: list, nullable: bool = False) -> None:
        self.name = name
        self.dtype = dtype
        self.nullable = nullable
        self.values = values


class DataFrame:
    __slots__ = ("columns", "rows")

    def __init__(self, columns: list, rows: int) -> None:
        self.columns = columns
        self.rows = rows

    def column(self, name: str) -> Column:
        for c in self.columns:
            if c.name == name:
                return c
        raise DataError("unknown column: " + name)

    def int_values(self, name: str) -> list:
        c = self.column(name)
        if c.dtype != INT:
            raise DataError("expected Int column: " + name)
        if None in c.values:
            raise DataError("null in column: " + name)
        return list(c.values)


def trusted_frame(columns: list) -> DataFrame:
    """Check the shape of columns derived from validated frames."""
    if not columns or len(columns) > 64:
        raise DataError("expected 1..64 columns")
    n = len(columns[0].values)
    if n > MAX_CELLS // len(columns):
        raise DataError("table exceeds 1048576 cells")
    seen = set()
    for c in columns:
        if len(c.values) != n:
            raise DataError("column length mismatch: " + c.name)
        if c.name in seen:
            raise DataError("duplicate column: " + c.name)
        seen.add(c.name)
    return DataFrame(columns, n)


def frame(columns: list) -> DataFrame:
    """Like trusted_frame, but also reject nulls in required columns and non-finite floats."""
    for c in columns:
        if not c.nullable and None in c.values:
            raise DataError("null in required column: " + c.name)
        if c.dtype == F64:
            isfinite = math.isfinite
            for v in c.values:
                if v is not None and not isfinite(v):
                    raise DataError("non-finite value: " + c.name)
    return trusted_frame(columns)


def gather(c: Column, indices: list) -> Column:
    vals = c.values
    return Column(c.name, c.dtype, [vals[i] for i in indices], c.nullable)


def outer_gather(c: Column, indices: list) -> Column:
    """gather where a negative index produces a null."""
    vals = c.values
    return Column(c.name, c.dtype, [vals[i] if i >= 0 else None for i in indices], True)


def filter_rows(df: DataFrame, mask: list) -> DataFrame:
    if len(mask) != df.rows:
        raise DataError("filter length mismatch")
    indices = [i for i, keep in enumerate(mask) if keep]
    return trusted_frame([gather(c, indices) for c in df.columns])


def string_key(df: DataFrame, name: str) -> Column:
    c = df.column(name)
    if c.dtype != STRING:
        raise DataError("expected String key")
    return c


def inner_join(left: DataFrame, right: DataFrame, key: str) -> DataFrame:
    return join(left, right, key, False)


def left_join(left: DataFrame, right: DataFrame, key: str) -> DataFrame:
    return join(left, right, key, True)


def join(left: DataFrame, right: DataFrame, key: str, outer: bool) -> DataFrame:
    lc = string_key(left, key)
    rc = string_key(right, key)
    width = len(left.columns) + len(right.columns) - 1
    if width > 64:
        raise DataError("too many joined columns")
    left_names = {c.name for c in left.columns}
    for c in right.columns:
        if c.name != key and c.name in left_names:
            raise DataError("duplicate column: " + c.name)
    index = {}
    for j, k in enumerate(rc.values):
        if k is not None:
            index.setdefault(k, []).append(j)
    no_match = [] if not outer else [-1]
    n = 0
    limit = MAX_CELLS // width
    for k in lc.values:
        m = len(index.get(k, no_match))
        n += m
        if n > limit:
            raise DataError("join exceeds 1048576 cells")
    li = []
    ri = []
    for i, k in enumerate(lc.values):
        for j in index.get(k, no_match):
            li.append(i)
            ri.append(j)
    out = [gather(c, li) for c in left.columns]
    for c in right.columns:
        if c.name != key:
            out.append(outer_gather(c, ri) if outer else gather(c, ri))
    return trusted_frame(out)


def sort_by(df: DataFrame, name: str, descending: bool) -> DataFrame:
    """Stable sort on one column; nulls go last in either direction."""
    vals = df.column(name).values
    present = [i for i, v in enumerate(vals) if v is not None]
    nulls = [i for i, v in enumerate(vals) if v is None]
    present.sort(key=vals.__getitem__, reverse=descending)
    ids = present + nulls
    return trusted_frame([gather(c, ids) for c in df.columns])


class Groups:
    __slots__ = ("source", "key", "buckets", "size")

    def __init__(self, source: DataFrame, key: Column, buckets: list, size: int) -> None:
        self.source = source
        self.key = key
        self.buckets = buckets  # group number per row, -1 for a missing key
        self.size = size


def group_by(df: DataFrame, key: str) -> Groups:
    c = string_key(df, key)
    index = {}
    first_vals = []
    buckets = []
    for k in c.values:
        if k is None:
            buckets.append(-1)
            continue
        b = index.get(k)
        if b is None:
            b = len(first_vals)
            if b >= MAX_CELLS // 2:
                raise DataError("aggregate exceeds 1048576 cells")
            index[k] = b
            first_vals.append(k)
        buckets.append(b)
    return Groups(df, Column(key, STRING, first_vals), buckets, len(first_vals))


SUM, COUNT, MIN, MAX, MEAN = "sum", "count", "min", "max", "mean"
INT_MIN = -(1 << 63)
INT_MAX = (1 << 63) - 1


def aggregate_column(g: Groups, name: str, op: str) -> Column:
    c = g.source.column(name)
    if c.dtype not in (INT, F64):
        raise DataError("expected Int or F64 measure")
    vals = c.values
    if op == COUNT:
        counts = [0] * g.size
        for j, v in zip(g.buckets, vals):
            if j >= 0 and v is not None:
                counts[j] += 1
        return Column(name, INT, counts)
    acc = [None] * g.size
    if op == MEAN:
        # std.data's incremental mean update.
        counts = [0] * g.size
        for j, v in zip(g.buckets, vals):
            if j < 0 or v is None:
                continue
            x = float(v)
            n = counts[j] + 1
            counts[j] = n
            old = acc[j]
            if old is None:
                old = x
            if (x < 0.0) != (old < 0.0):
                acc[j] = old * (1.0 - 1.0 / n) + x / n
            else:
                acc[j] = old + (x - old) / n
        return Column(name, F64, acc, True)
    for j, v in zip(g.buckets, vals):
        if j < 0 or v is None:
            continue
        old = acc[j]
        if op == SUM:
            acc[j] = (0 if old is None else old) + v
        elif old is None or (op == MAX and v > old) or (op == MIN and v < old):
            acc[j] = v
    if op == SUM and c.dtype == INT:
        for s in acc:
            if s is not None and not INT_MIN <= s <= INT_MAX:
                raise DataError("integer sum overflow")
    return Column(name, c.dtype, acc, True)


def aggregate(g: Groups, name: str, op: str) -> DataFrame:
    return frame([g.key, aggregate_column(g, name, op)])


def group_mean(df: DataFrame, key: str, measure: str) -> DataFrame:
    return aggregate(group_by(df, key), measure, MEAN)


def lcg(state: int) -> int:
    return (state * 1103515245 + 12345) & MASK31


def build_fact_table(n: int) -> DataFrame:
    s = 42
    id1 = []
    id2 = []
    id3 = []
    v1 = []
    v3 = []
    high_card = n // 100 if n // 100 > 0 else 1
    for i in range(n):
        s = lcg(s)
        id1.append("id" + str(s % 100))
        s = lcg(s)
        id2.append("id" + str(s % 100))
        s = lcg(s)
        id3.append("id" + str(s % high_card))
        s = lcg(s)
        v1.append(s % 5 + 1)
        s = lcg(s)
        if i % 20 == 0:
            v3.append(None)
        else:
            v3.append(float(s % 10000) / 100.0)
    return frame([
        Column("id1", STRING, id1),
        Column("id2", STRING, id2),
        Column("id3", STRING, id3),
        Column("v1", INT, v1),
        Column("v3", F64, v3, True),
    ])


def build_dim_table(key_col: str, count: int, val_col: str) -> DataFrame:
    keys = []
    vals = []
    for i in range(count):
        keys.append("id" + str(i))
        vals.append(float(i) * 1.5 + 0.5)
    return frame([Column(key_col, STRING, keys), Column(val_col, F64, vals)])


def ms_since(start: int) -> str:
    return f"{(time.perf_counter_ns() - start) / 1.0e6:.2f}"


def main() -> None:
    print(f"H2Oai db-benchmark Subset (Python, N={N_ROWS} rows)")

    t_gen = time.perf_counter_ns()
    df = build_fact_table(N_ROWS)
    dim_small = build_dim_table("id1", 100, "w1")
    dim_half = build_dim_table("id2", 50, "w2")
    gen_ms = ms_since(t_gen)
    print(f"data generation: {gen_ms} ms (rows={df.rows})")

    # Q1: sum(v1) by id1 (100 groups)
    t1 = time.perf_counter_ns()
    g1 = group_by(df, "id1")
    q1 = aggregate(g1, "v1", SUM)
    q1_ms = ms_since(t1)
    assert q1.rows == 100
    print(f"Q1 groupby(id1) sum(v1):                  {q1_ms} ms (groups={q1.rows})")

    # Q2: mean(v3) by id2 (100 groups, nullable F64)
    t2 = time.perf_counter_ns()
    g2 = group_by(df, "id2")
    q2 = aggregate(g2, "v3", MEAN)
    q2_ms = ms_since(t2)
    assert q2.rows == 100
    print(f"Q2 groupby(id2) mean(v3, nullable):       {q2_ms} ms (groups={q2.rows})")

    # Q3: high-cardinality groupby(id3) sum(v1), mean(v3), count(v1)
    t3 = time.perf_counter_ns()
    g3 = group_by(df, "id3")
    q3_sum = aggregate(g3, "v1", SUM)
    q3_mean = aggregate(g3, "v3", MEAN)
    q3_cnt = aggregate(g3, "v1", COUNT)
    q3_ms = ms_since(t3)
    assert q3_sum.rows == q3_mean.rows and q3_sum.rows == q3_cnt.rows
    print(f"Q3 groupby(id3, high-card) sum/mean/cnt:  {q3_ms} ms (groups={q3_sum.rows})")

    # Q4: groupby(id1) max(v3) + sort descending
    t4 = time.perf_counter_ns()
    q4_max = aggregate(g1, "v3", MAX)
    q4_sorted = sort_by(q4_max, "v3", True)
    q4_ms = ms_since(t4)
    assert q4_sorted.rows == 100
    print(f"Q4 groupby(id1) max(v3) + sort_by desc:   {q4_ms} ms")

    # J1: inner_join(df, dim_small, "id1") -> 6 cols * 100k = 600k cells
    t5 = time.perf_counter_ns()
    j1 = inner_join(df, dim_small, "id1")
    j1_ms = ms_since(t5)
    assert j1.rows == N_ROWS
    print(f"J1 inner_join(100k x 100 on id1):         {j1_ms} ms (rows={j1.rows})")

    # J2: left_join(df, dim_half, "id2") -> unmatched keys become None
    t6 = time.perf_counter_ns()
    j2 = left_join(df, dim_half, "id2")
    j2_ms = ms_since(t6)
    assert j2.rows == N_ROWS
    print(f"J2 left_join(100k x 50 on id2):           {j2_ms} ms (rows={j2.rows})")

    # F1: filter(v1 >= 3) + group_mean(id1, v3)
    t7 = time.perf_counter_ns()
    v1_vals = df.int_values("v1")
    mask = [False] * N_ROWS
    for i in range(N_ROWS):
        mask[i] = v1_vals[i] >= 3
    filtered = filter_rows(df, mask)
    f1 = group_mean(filtered, "id1", "v3")
    f1_ms = ms_since(t7)
    assert f1.rows == 100
    print(f"F1 filter(v1>=3) + group_mean(id1, v3):   {f1_ms} ms (kept={filtered.rows})")


if __name__ == "__main__":
    try:
        main()
    except DataError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
