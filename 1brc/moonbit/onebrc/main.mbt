///|
struct Stat {
  mut min : Int64
  mut max : Int64
  mut sum : Int64
  mut count : Int64
}

///|
fn format_tenths(tenths : Int64) -> String {
  let sign = if tenths < 0L { "-" } else { "" }
  let abs_v = if tenths < 0L { -tenths } else { tenths }
  "\{sign}\{abs_v / 10L}.\{abs_v % 10L}"
}

///|
fn format_mean(total : Int64, count : Int64) -> String {
  let r = @benchutil.round_half_away(total.to_double() / count.to_double()).to_int64()
  if r == 0L && total < 0L {
    return "-0.0"
  }
  format_tenths(r)
}

///|
fn parse_temp_tenths(data : Bytes, start : Int, end : Int) -> Int64 {
  let mut i = start
  let mut neg = false
  if i < end && data[i] == b'-' {
    neg = true
    i += 1
  }
  let mut val = 0L
  while i < end {
    let b = data[i].to_int()
    if b >= 48 && b <= 57 {
      val = val * 10L + (b - 48).to_int64()
    }
    i += 1
  }
  if neg {
    -val
  } else {
    val
  }
}

///|
fn compare_bytes(a : BytesView, b : BytesView) -> Int {
  let na = a.length()
  let nb = b.length()
  let lim = if na < nb { na } else { nb }
  for i in 0..<lim {
    let ba = a[i].to_int()
    let bb = b[i].to_int()
    if ba != bb {
      return ba - bb
    }
  }
  na - nb
}

///|
fn aggregate(path : String) -> (Map[BytesView, Stat], Int64) {
  let data = @fs.read_file_to_bytes(path) catch {
    _ => abort("failed to read file: " + path)
  }
  let stats : Map[BytesView, Stat] = {}
  let mut rows = 0L
  let n = data.length()
  let mut line_start = 0
  for i in 0..<=n {
    if i == n || data[i] == b'\n' {
      let mut line_end = i
      if line_end > line_start && data[line_end - 1] == b'\r' {
        line_end -= 1
      }
      if line_end > line_start {
        let mut semi = line_end - 1
        while semi >= line_start && data[semi] != b';' {
          semi -= 1
        }
        if semi > line_start {
          let name = data[line_start:semi]
          let t = parse_temp_tenths(data, semi + 1, line_end)
          match stats.get(name) {
            None => stats[name] = { min: t, max: t, sum: t, count: 1L }
            Some(st) => {
              if t < st.min {
                st.min = t
              }
              if t > st.max {
                st.max = t
              }
              st.sum += t
              st.count += 1L
            }
          }
          rows += 1L
        }
      }
      line_start = i + 1
    }
  }
  (stats, rows)
}

///|
fn main {
  let args = @env.args()
  let path = if args.length() > 1 { args[1] } else { "measurements.txt" }
  let print_all = args.length() > 2 && args[2] == "--full"

  let t0 = @bench.monotonic_clock_start()
  let (stats, rows) = aggregate(path)
  let elapsed = @bench.monotonic_clock_end(t0) / 1.0e6

  let entries : Array[(BytesView, Stat)] = []
  stats.each(fn(k, v) { entries.push((k, v)) })
  entries.sort_by(fn(a, b) { compare_bytes(a.0, b.0) })

  let sb = StringBuilder::new()
  sb.write_char('{')
  let limit = if print_all {
    entries.length()
  } else if entries.length() < 5 {
    entries.length()
  } else {
    5
  }
  for i in 0..<limit {
    if i > 0 {
      sb.write_string(", ")
    }
    let (raw, st) = entries[i]
    sb.write_string(@utf8.decode_lossy(raw))
    sb.write_char('=')
    sb.write_string(format_tenths(st.min))
    sb.write_char('/')
    sb.write_string(format_mean(st.sum, st.count))
    sb.write_char('/')
    sb.write_string(format_tenths(st.max))
  }
  if print_all {
    sb.write_char('}')
  } else {
    sb.write_string(", ...} (\{entries.length()} stations)")
  }
  println(sb.to_string())
  let rate = if elapsed > 0.0 { rows.to_double() / elapsed } else { 0.0 }
  println(
    "1BRC: \{rows} rows in \{@benchutil.fmt_fixed(elapsed, 3)} s (\{@benchutil.fmt_fixed(rate, 0)} rows/s)",
  )
}
