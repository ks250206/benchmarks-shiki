///|
const MASK31 : Int64 = 2147483647L

///|
const MASK31_F : Double = 2147483647.0

///|
fn lcg_next(state : Int64) -> Int64 {
  (state * 1103515245L + 12345L) & MASK31
}

///|
fn fib(n : Int) -> Int {
  if n < 2 {
    n
  } else {
    fib(n - 1) + fib(n - 2)
  }
}

///|
fn to_hex_lower(n : Int64) -> String {
  if n == 0L {
    return "0"
  }
  let digits = "0123456789abcdef"
  let buf = FixedArray::make(16, '0')
  let mut v = n
  let mut len = 0
  while v > 0L {
    let d = (v & 15L).to_int()
    buf[len] = digits.code_unit_at(d).to_int().unsafe_to_char()
    len += 1
    v = v >> 4
  }
  let sb = StringBuilder::new()
  for i = len - 1; i >= 0; i = i - 1 {
    sb.write_char(buf[i])
  }
  sb.to_string()
}

///|
fn parse_hex(s : String) -> Int64 {
  let mut acc = 0L
  for i in 0..<s.length() {
    let code = s.code_unit_at(i).to_int()
    let digit = if code >= 48 && code <= 57 {
      code - 48
    } else if code >= 97 && code <= 102 {
      code - 87
    } else {
      code - 55
    }
    acc = acc * 16L + digit.to_int64()
  }
  acc
}

///|
fn parse_integers(trials : Int) -> Int {
  let mut state = 42L
  let mut ok = 0
  for _ in 0..<trials {
    state = lcg_next(state)
    let hex_str = to_hex_lower(state)
    if parse_hex(hex_str) == state {
      ok += 1
    }
  }
  ok
}

///|
fn mandel_point(cr : Double, ci : Double) -> Int {
  let mut zr = cr
  let mut zi = ci
  for n in 0..<80 {
    if zr * zr + zi * zi > 4.0 {
      return n
    }
    let nr = zr * zr - zi * zi + cr
    let ni = 2.0 * zr * zi + ci
    zr = nr
    zi = ni
  }
  80
}

///|
fn mandel_perf() -> Int {
  let mut total = 0
  for r in 0..<26 {
    let cr = -2.0 + r.to_double() * 0.1
    for i in 0..<21 {
      let ci = -1.0 + i.to_double() * 0.1
      total += mandel_point(cr, ci)
    }
  }
  total
}

///|
fn qsort_rec(a : FixedArray[Double], lo : Int, hi : Int) -> Unit {
  let mut i = lo
  let mut j = hi
  let pivot = a[(lo + hi) / 2]
  while i <= j {
    while a[i] < pivot {
      i += 1
    }
    while a[j] > pivot {
      j -= 1
    }
    if i <= j {
      let tmp = a[i]
      a[i] = a[j]
      a[j] = tmp
      i += 1
      j -= 1
    }
  }
  if lo < j {
    qsort_rec(a, lo, j)
  }
  if i < hi {
    qsort_rec(a, i, hi)
  }
}

///|
fn quicksort_perf(n : Int) -> Bool {
  let mut state = 12345L
  let arr = FixedArray::make(n, 0.0)
  for i in 0..<n {
    state = lcg_next(state)
    arr[i] = state.to_double() / MASK31_F
  }
  qsort_rec(arr, 0, n - 1)
  for i in 1..<n {
    if arr[i - 1] > arr[i] {
      return false
    }
  }
  true
}

///|
fn pi_sum() -> Double {
  let mut total = 0.0
  for _ in 0..<500 {
    total = 0.0
    for k in 1..<=10000 {
      let kf = k.to_double()
      total += 1.0 / (kf * kf)
    }
  }
  total
}

///|
fn mat_mul_small(
  a : FixedArray[Double],
  b : FixedArray[Double],
  rows : Int,
  inner : Int,
  cols : Int,
) -> FixedArray[Double] {
  let out = FixedArray::make(rows * cols, 0.0)
  for i in 0..<rows {
    for j in 0..<cols {
      let mut s = 0.0
      for k in 0..<inner {
        s += a[i * inner + k] * b[k * cols + j]
      }
      out[i * cols + j] = s
    }
  }
  out
}

///|
fn rand_mat_stat(t : Int) -> (Double, Double) {
  let n = 5
  let mut state = 98765L
  let v = FixedArray::make(t, 0.0)
  let w = FixedArray::make(t, 0.0)
  for i in 0..<t {
    let p = FixedArray::make(n * 4 * n, 0.0)
    for k in 0..<(n * 4 * n) {
      state = lcg_next(state)
      p[k] = state.to_double() / MASK31_F - 0.5
    }
    let pt = FixedArray::make(4 * n * n, 0.0)
    for r in 0..<n {
      for c in 0..<(4 * n) {
        pt[c * n + r] = p[r * (4 * n) + c]
      }
    }
    let m1 = mat_mul_small(p, pt, n, 4 * n, n)
    let m2 = mat_mul_small(m1, m1, n, n, n)
    let m4 = mat_mul_small(m2, m2, n, n, n)
    let mut tr = 0.0
    for d in 0..<n {
      tr += m4[d * n + d]
    }
    v[i] = tr
    w[i] = tr * 0.5
  }
  let mut mean_v = 0.0
  let mut mean_w = 0.0
  for i in 0..<t {
    mean_v += v[i]
    mean_w += w[i]
  }
  mean_v /= t.to_double()
  mean_w /= t.to_double()
  let mut var_v = 0.0
  let mut var_w = 0.0
  for i in 0..<t {
    let dv = v[i] - mean_v
    let dw = w[i] - mean_w
    var_v += dv * dv
    var_w += dw * dw
  }
  let denom = (t - 1).to_double()
  ((var_v / denom).sqrt() / mean_v, (var_w / denom).sqrt() / mean_w)
}

///|
fn rand_mat_mul(n : Int) -> Double {
  let mut state = 54321L
  let a = FixedArray::makei(n, fn(_) { FixedArray::make(n, 0.0) })
  let b = FixedArray::makei(n, fn(_) { FixedArray::make(n, 0.0) })
  for i in 0..<n {
    let ra = a[i]
    let rb = b[i]
    for j in 0..<n {
      state = lcg_next(state)
      ra[j] = state.to_double() / MASK31_F
      state = lcg_next(state)
      rb[j] = state.to_double() / MASK31_F
    }
  }
  let bt = FixedArray::makei(n, fn(j) {
    FixedArray::makei(n, fn(i) { b[i][j] })
  })
  let mut acc = 0.0
  for i in 0..<n {
    let ai = a[i]
    for j in 0..<n {
      let btj = bt[j]
      let mut s = 0.0
      for k in 0..<n {
        s += ai[k] * btj[k]
      }
      if i == j {
        acc += s
      }
    }
  }
  acc
}

///|
fn bench_ms(name : String, runs : Int, work : () -> Unit) -> Unit {
  work()
  let mut best_ms = 1.0e18
  for _ in 0..<runs {
    let t0 = @bench.monotonic_clock_start()
    work()
    let ms = @bench.monotonic_clock_end(t0) / 1000.0
    if ms < best_ms {
      best_ms = ms
    }
  }
  println("\{name}: \{@benchutil.fmt_fixed(best_ms, 3)} ms")
}

///|
fn main {
  if fib(20) != 6765 {
    abort("fib(20) != 6765")
  }
  if parse_integers(1000) != 1000 {
    abort("parse_integers(1000) != 1000")
  }
  if mandel_perf() != 14791 {
    abort("mandel_perf() != 14791")
  }
  if !quicksort_perf(5000) {
    abort("quicksort_perf(5000) failed")
  }
  if (pi_sum() - 1.6448340718480652).abs() >= 1.0e-12 {
    abort("pi_sum failed")
  }

  println("Julia Microbenchmarks (MoonBit, best of 5 runs)")
  bench_ms("recursion_fibonacci (fib 20)", 5, fn() { ignore(fib(20)) })
  bench_ms("parse_integers (1000 hex)", 5, fn() { ignore(parse_integers(1000)) })
  bench_ms("userfunc_mandelbrot", 5, fn() { ignore(mandel_perf()) })
  bench_ms("recursion_quicksort (5000)", 5, fn() {
    ignore(quicksort_perf(5000))
  })
  bench_ms("iteration_pi_sum", 5, fn() { ignore(pi_sum()) })
  bench_ms("matrix_statistics (t=1000)", 5, fn() { ignore(rand_mat_stat(1000)) })
  bench_ms("matrix_multiply (200x200)", 3, fn() { ignore(rand_mat_mul(200)) })
}
