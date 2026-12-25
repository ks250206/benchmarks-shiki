///|
const N_ROWS : Int = 1000000

///|
const MASK31 : Int64 = 2147483647L

///|
const JOIN_CELLS : Int = 1048576

///|
enum ColData {
  StrCol(Array[String?])
  IntCol(Array[Int64?])
  F64Col(Array[Double?])
}

///|
fn ColData::length(self : ColData) -> Int {
  match self {
    StrCol(a) => a.length()
    IntCol(a) => a.length()
    F64Col(a) => a.length()
  }
}

///|
struct Column {
  name : String
  nullable : Bool
  data : ColData
}

///|
struct DataFrame {
  columns : Array[Column]
  rows : Int
}

///|
fn DataFrame::column(self : DataFrame, name : String) -> Column {
  for c in self.columns {
    if c.name == name {
      return c
    }
  }
  abort("unknown column: " + name)
}

///|
fn DataFrame::int_values(self : DataFrame, name : String) -> Array[Int64] {
  let c = self.column(name)
  match c.data {
    IntCol(vals) => {
      let out : Array[Int64] = Array::new(capacity=vals.length())
      for v in vals {
        match v {
          Some(x) => out.push(x)
          None => abort("null in column: " + name)
        }
      }
      out
    }
    _ => abort("expected Int column: " + name)
  }
}

///|
fn trusted_frame(columns : Array[Column]) -> DataFrame {
  if columns.length() == 0 || columns.length() > 64 {
    abort("expected 1..64 columns")
  }
  let n = columns[0].data.length()
  let seen : Map[String, Bool] = {}
  for c in columns {
    if c.data.length() != n {
      abort("column length mismatch: " + c.name)
    }
    if seen.contains(c.name) {
      abort("duplicate column: " + c.name)
    }
    seen[c.name] = true
  }
  { columns, rows: n }
}

///|
fn frame(columns : Array[Column]) -> DataFrame {
  for c in columns {
    match c.data {
      StrCol(vals) =>
        if !c.nullable {
          for v in vals {
            if v is None {
              abort("null in required column: " + c.name)
            }
          }
        }
      IntCol(vals) =>
        if !c.nullable {
          for v in vals {
            if v is None {
              abort("null in required column: " + c.name)
            }
          }
        }
      F64Col(vals) =>
        for v in vals {
          match v {
            None =>
              if !c.nullable {
                abort("null in required column: " + c.name)
              }
            Some(x) =>
              if x.is_nan() || x.is_inf() {
                abort("non-finite value: " + c.name)
              }
          }
        }
    }
  }
  trusted_frame(columns)
}

///|
fn gather(c : Column, indices : Array[Int]) -> Column {
  let n = indices.length()
  let data = match c.data {
    StrCol(vals) => {
      let out : Array[String?] = Array::new(capacity=n)
      for idx in indices {
        out.push(vals[idx])
      }
      StrCol(out)
    }
    IntCol(vals) => {
      let out : Array[Int64?] = Array::new(capacity=n)
      for idx in indices {
        out.push(vals[idx])
      }
      IntCol(out)
    }
    F64Col(vals) => {
      let out : Array[Double?] = Array::new(capacity=n)
      for idx in indices {
        out.push(vals[idx])
      }
      F64Col(out)
    }
  }
  { name: c.name, nullable: c.nullable, data }
}

///|
fn outer_gather(c : Column, indices : Array[Int]) -> Column {
  let n = indices.length()
  let data = match c.data {
    StrCol(vals) => {
      let out : Array[String?] = Array::new(capacity=n)
      for idx in indices {
        out.push(if idx >= 0 { vals[idx] } else { None })
      }
      StrCol(out)
    }
    IntCol(vals) => {
      let out : Array[Int64?] = Array::new(capacity=n)
      for idx in indices {
        out.push(if idx >= 0 { vals[idx] } else { None })
      }
      IntCol(out)
    }
    F64Col(vals) => {
      let out : Array[Double?] = Array::new(capacity=n)
      for idx in indices {
        out.push(if idx >= 0 { vals[idx] } else { None })
      }
      F64Col(out)
    }
  }
  { name: c.name, nullable: true, data }
}

///|
fn filter_rows(df : DataFrame, mask : FixedArray[Bool]) -> DataFrame {
  if mask.length() != df.rows {
    abort("filter length mismatch")
  }
  let indices : Array[Int] = Array::new(capacity=df.rows)
  for i in 0..<mask.length() {
    if mask[i] {
      indices.push(i)
    }
  }
  let out : Array[Column] = []
  for c in df.columns {
    out.push(gather(c, indices))
  }
  trusted_frame(out)
}

///|
fn string_key_vals(df : DataFrame, name : String) -> Array[String?] {
  let c = df.column(name)
  match c.data {
    StrCol(vals) => vals
    _ => abort("expected String key")
  }
}

///|
fn join_df(
  left : DataFrame,
  right : DataFrame,
  key : String,
  outer : Bool,
) -> DataFrame {
  let lvals = string_key_vals(left, key)
  let rvals = string_key_vals(right, key)
  let width = left.columns.length() + right.columns.length() - 1
  if width > 64 {
    abort("too many joined columns")
  }
  let left_names : Map[String, Bool] = {}
  for c in left.columns {
    left_names[c.name] = true
  }
  for c in right.columns {
    if c.name != key && left_names.contains(c.name) {
      abort("duplicate column: " + c.name)
    }
  }
  let index : Map[String, Array[Int]] = {}
  for j in 0..<rvals.length() {
    match rvals[j] {
      Some(k) =>
        match index.get(k) {
          Some(arr) => arr.push(j)
          None => index[k] = [j]
        }
      None => ()
    }
  }
  let no_match : Array[Int] = if outer { [-1] } else { [] }
  let sum_rows = left.rows + right.rows
  let cell_lim = JOIN_CELLS / width
  let limit = if sum_rows > cell_lim { sum_rows } else { cell_lim }
  let mut n = 0
  for k_opt in lvals {
    let matches = match k_opt {
      Some(k) =>
        match index.get(k) {
          Some(arr) => arr
          None => no_match
        }
      None => no_match
    }
    n += matches.length()
    if n > limit {
      abort("join exceeds limit")
    }
  }
  let li : Array[Int] = Array::new(capacity=n)
  let ri : Array[Int] = Array::new(capacity=n)
  for i in 0..<lvals.length() {
    let matches = match lvals[i] {
      Some(k) =>
        match index.get(k) {
          Some(arr) => arr
          None => no_match
        }
      None => no_match
    }
    for j in matches {
      li.push(i)
      ri.push(j)
    }
  }
  let out : Array[Column] = []
  for c in left.columns {
    out.push(gather(c, li))
  }
  for c in right.columns {
    if c.name != key {
      out.push(if outer { outer_gather(c, ri) } else { gather(c, ri) })
    }
  }
  trusted_frame(out)
}

///|
fn sort_by(df : DataFrame, name : String, descending : Bool) -> DataFrame {
  let c = df.column(name)
  let present : Array[Int] = []
  let nulls : Array[Int] = []
  match c.data {
    F64Col(vals) => {
      for i in 0..<vals.length() {
        if vals[i] is None {
          nulls.push(i)
        } else {
          present.push(i)
        }
      }
      present.sort_by(fn(a, b) {
        let va = vals[a].unwrap()
        let vb = vals[b].unwrap()
        let cmp = if va < vb { -1 } else if va > vb { 1 } else { 0 }
        if descending {
          -cmp
        } else {
          cmp
        }
      })
    }
    IntCol(vals) => {
      for i in 0..<vals.length() {
        if vals[i] is None {
          nulls.push(i)
        } else {
          present.push(i)
        }
      }
      present.sort_by(fn(a, b) {
        let va = vals[a].unwrap()
        let vb = vals[b].unwrap()
        let cmp = va.compare(vb)
        if descending {
          -cmp
        } else {
          cmp
        }
      })
    }
    StrCol(vals) => {
      for i in 0..<vals.length() {
        if vals[i] is None {
          nulls.push(i)
        } else {
          present.push(i)
        }
      }
      present.sort_by(fn(a, b) {
        let va = vals[a].unwrap()
        let vb = vals[b].unwrap()
        let cmp = va.compare(vb)
        if descending {
          -cmp
        } else {
          cmp
        }
      })
    }
  }
  for idx in nulls {
    present.push(idx)
  }
  let out : Array[Column] = []
  for col in df.columns {
    out.push(gather(col, present))
  }
  trusted_frame(out)
}

///|
struct Groups {
  source : DataFrame
  key : Column
  buckets : FixedArray[Int]
  size : Int
}

///|
fn group_by(df : DataFrame, key : String) -> Groups {
  let vals = string_key_vals(df, key)
  let n = vals.length()
  let index : Map[String, Int] = {}
  let first_vals : Array[String?] = []
  let buckets = FixedArray::make(n, -1)
  for i in 0..<n {
    match vals[i] {
      None => buckets[i] = -1
      Some(k) => {
        let b = match index.get(k) {
          Some(existing) => existing
          None => {
            let nb = first_vals.length()
            index[k] = nb
            first_vals.push(Some(k))
            nb
          }
        }
        buckets[i] = b
      }
    }
  }
  {
    source: df,
    key: { name: key, nullable: false, data: StrCol(first_vals) },
    buckets,
    size: first_vals.length(),
  }
}

///|
enum AggOp {
  Sum
  Count
  Min
  Max
  Mean
}

///|
fn aggregate_column(g : Groups, name : String, op : AggOp) -> Column {
  let c = g.source.column(name)
  let buckets = g.buckets
  let size = g.size
  match op {
    Count => {
      let counts : Array[Int64?] = Array::make(size, Some(0L))
      match c.data {
        IntCol(vals) =>
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j >= 0 && vals[i] is Some(_) {
              counts[j] = Some(counts[j].unwrap() + 1L)
            }
          }
        F64Col(vals) =>
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j >= 0 && vals[i] is Some(_) {
              counts[j] = Some(counts[j].unwrap() + 1L)
            }
          }
        StrCol(_) => abort("expected Int or F64 measure")
      }
      { name, nullable: false, data: IntCol(counts) }
    }
    Mean => {
      let acc : Array[Double?] = Array::make(size, None)
      let counts = FixedArray::make(size, 0)
      match c.data {
        F64Col(vals) =>
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j < 0 {
              continue
            }
            match vals[i] {
              None => continue
              Some(x) => {
                let n = counts[j] + 1
                counts[j] = n
                let old = match acc[j] {
                  Some(v) => v
                  None => x
                }
                let nf = n.to_double()
                if (x < 0.0) != (old < 0.0) {
                  acc[j] = Some(old * (1.0 - 1.0 / nf) + x / nf)
                } else {
                  acc[j] = Some(old + (x - old) / nf)
                }
              }
            }
          }
        IntCol(vals) =>
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j < 0 {
              continue
            }
            match vals[i] {
              None => continue
              Some(vi) => {
                let x = vi.to_double()
                let n = counts[j] + 1
                counts[j] = n
                let old = match acc[j] {
                  Some(v) => v
                  None => x
                }
                let nf = n.to_double()
                if (x < 0.0) != (old < 0.0) {
                  acc[j] = Some(old * (1.0 - 1.0 / nf) + x / nf)
                } else {
                  acc[j] = Some(old + (x - old) / nf)
                }
              }
            }
          }
        StrCol(_) => abort("expected Int or F64 measure")
      }
      { name, nullable: true, data: F64Col(acc) }
    }
    Sum =>
      match c.data {
        IntCol(vals) => {
          let acc : Array[Int64?] = Array::make(size, None)
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j < 0 {
              continue
            }
            match vals[i] {
              None => continue
              Some(v) =>
                acc[j] = match acc[j] {
                  None => Some(v)
                  Some(old) => Some(old + v)
                }
            }
          }
          { name, nullable: true, data: IntCol(acc) }
        }
        F64Col(vals) => {
          let acc : Array[Double?] = Array::make(size, None)
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j < 0 {
              continue
            }
            match vals[i] {
              None => continue
              Some(v) =>
                acc[j] = match acc[j] {
                  None => Some(v)
                  Some(old) => Some(old + v)
                }
            }
          }
          { name, nullable: true, data: F64Col(acc) }
        }
        StrCol(_) => abort("expected Int or F64 measure")
      }
    Max | Min => {
      let is_max = op is Max
      match c.data {
        IntCol(vals) => {
          let acc : Array[Int64?] = Array::make(size, None)
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j < 0 {
              continue
            }
            match vals[i] {
              None => continue
              Some(v) =>
                match acc[j] {
                  None => acc[j] = Some(v)
                  Some(old) =>
                    if (is_max && v > old) || (!is_max && v < old) {
                      acc[j] = Some(v)
                    }
                }
            }
          }
          { name, nullable: true, data: IntCol(acc) }
        }
        F64Col(vals) => {
          let acc : Array[Double?] = Array::make(size, None)
          for i in 0..<vals.length() {
            let j = buckets[i]
            if j < 0 {
              continue
            }
            match vals[i] {
              None => continue
              Some(v) =>
                match acc[j] {
                  None => acc[j] = Some(v)
                  Some(old) =>
                    if (is_max && v > old) || (!is_max && v < old) {
                      acc[j] = Some(v)
                    }
                }
            }
          }
          { name, nullable: true, data: F64Col(acc) }
        }
        StrCol(_) => abort("expected Int or F64 measure")
      }
    }
  }
}

///|
fn aggregate(g : Groups, name : String, op : AggOp) -> DataFrame {
  frame([g.key, aggregate_column(g, name, op)])
}

///|
fn group_mean(df : DataFrame, key : String, measure : String) -> DataFrame {
  aggregate(group_by(df, key), measure, Mean)
}

///|
fn lcg(state : Int64) -> Int64 {
  (state * 1103515245L + 12345L) & MASK31
}

///|
fn build_fact_table(n : Int) -> DataFrame {
  let mut s = 42L
  let id1 : Array[String?] = Array::new(capacity=n)
  let id2 : Array[String?] = Array::new(capacity=n)
  let id3 : Array[String?] = Array::new(capacity=n)
  let v1 : Array[Int64?] = Array::new(capacity=n)
  let v3 : Array[Double?] = Array::new(capacity=n)
  let high_card = if n / 100 > 0 { (n / 100).to_int64() } else { 1L }
  for i in 0..<n {
    s = lcg(s)
    id1.push(Some("id" + (s % 100L).to_string()))
    s = lcg(s)
    id2.push(Some("id" + (s % 100L).to_string()))
    s = lcg(s)
    id3.push(Some("id" + (s % high_card).to_string()))
    s = lcg(s)
    v1.push(Some(s % 5L + 1L))
    s = lcg(s)
    if i % 20 == 0 {
      v3.push(None)
    } else {
      v3.push(Some((s % 10000L).to_double() / 100.0))
    }
  }
  frame([
    { name: "id1", nullable: false, data: StrCol(id1) },
    { name: "id2", nullable: false, data: StrCol(id2) },
    { name: "id3", nullable: false, data: StrCol(id3) },
    { name: "v1", nullable: false, data: IntCol(v1) },
    { name: "v3", nullable: true, data: F64Col(v3) },
  ])
}

///|
fn build_dim_table(
  key_col : String,
  count : Int,
  val_col : String,
) -> DataFrame {
  let keys : Array[String?] = Array::new(capacity=count)
  let vals : Array[Double?] = Array::new(capacity=count)
  for i in 0..<count {
    keys.push(Some("id" + i.to_string()))
    vals.push(Some(i.to_double() * 1.5 + 0.5))
  }
  frame([
    { name: key_col, nullable: false, data: StrCol(keys) },
    { name: val_col, nullable: false, data: F64Col(vals) },
  ])
}

///|
fn ms_since(start : @bench.Timestamp) -> String {
  @benchutil.fmt_fixed(@bench.monotonic_clock_end(start) / 1000.0, 2)
}

///|
fn main {
  println("H2Oai db-benchmark Subset (MoonBit, N=\{N_ROWS} rows)")

  let t_gen = @bench.monotonic_clock_start()
  let df = build_fact_table(N_ROWS)
  let dim_small = build_dim_table("id1", 100, "w1")
  let dim_half = build_dim_table("id2", 50, "w2")
  let gen_ms = ms_since(t_gen)
  println("data generation: \{gen_ms} ms (rows=\{df.rows})")

  let t1 = @bench.monotonic_clock_start()
  let g1 = group_by(df, "id1")
  let q1 = aggregate(g1, "v1", Sum)
  let q1_ms = ms_since(t1)
  if q1.rows != 100 {
    abort("Q1 failed")
  }
  println("Q1 groupby(id1) sum(v1):                  \{q1_ms} ms (groups=\{q1.rows})")

  let t2 = @bench.monotonic_clock_start()
  let g2 = group_by(df, "id2")
  let q2 = aggregate(g2, "v3", Mean)
  let q2_ms = ms_since(t2)
  if q2.rows != 100 {
    abort("Q2 failed")
  }
  println("Q2 groupby(id2) mean(v3, nullable):       \{q2_ms} ms (groups=\{q2.rows})")

  let t3 = @bench.monotonic_clock_start()
  let g3 = group_by(df, "id3")
  let q3_sum = aggregate(g3, "v1", Sum)
  let q3_mean = aggregate(g3, "v3", Mean)
  let q3_cnt = aggregate(g3, "v1", Count)
  let q3_ms = ms_since(t3)
  if q3_sum.rows != q3_mean.rows || q3_sum.rows != q3_cnt.rows {
    abort("Q3 failed")
  }
  println(
    "Q3 groupby(id3, high-card) sum/mean/cnt:  \{q3_ms} ms (groups=\{q3_sum.rows})",
  )

  let t4 = @bench.monotonic_clock_start()
  let q4_max = aggregate(g1, "v3", Max)
  let q4_sorted = sort_by(q4_max, "v3", true)
  let q4_ms = ms_since(t4)
  if q4_sorted.rows != 100 {
    abort("Q4 failed")
  }
  println("Q4 groupby(id1) max(v3) + sort_by desc:   \{q4_ms} ms")

  let t5 = @bench.monotonic_clock_start()
  let j1 = join_df(df, dim_small, "id1", false)
  let j1_ms = ms_since(t5)
  if j1.rows != N_ROWS {
    abort("J1 failed")
  }
  println("J1 inner_join(1M x 100 on id1):           \{j1_ms} ms (rows=\{j1.rows})")

  let t6 = @bench.monotonic_clock_start()
  let j2 = join_df(df, dim_half, "id2", true)
  let j2_ms = ms_since(t6)
  if j2.rows != N_ROWS {
    abort("J2 failed")
  }
  println("J2 left_join(1M x 50 on id2):             \{j2_ms} ms (rows=\{j2.rows})")

  let t7 = @bench.monotonic_clock_start()
  let v1_vals = df.int_values("v1")
  let mask = FixedArray::makei(N_ROWS, fn(i) { v1_vals[i] >= 3L })
  let filtered = filter_rows(df, mask)
  let f1 = group_mean(filtered, "id1", "v3")
  let f1_ms = ms_since(t7)
  if f1.rows != 100 {
    abort("F1 failed")
  }
  println(
    "F1 filter(v1>=3) + group_mean(id1, v3):   \{f1_ms} ms (kept=\{filtered.rows})",
  )
}
