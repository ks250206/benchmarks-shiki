///|
fn pidigits(count : Int) -> String {
  let mut q = @bigint.BigInt::from_int(1)
  let mut r = @bigint.BigInt::from_int(0)
  let mut t = @bigint.BigInt::from_int(1)
  let mut k = @bigint.BigInt::from_int(1)
  let mut n = @bigint.BigInt::from_int(3)
  let mut l = @bigint.BigInt::from_int(3)

  let c1 = @bigint.BigInt::from_int(1)
  let c2 = @bigint.BigInt::from_int(2)
  let c3 = @bigint.BigInt::from_int(3)
  let c4 = @bigint.BigInt::from_int(4)
  let c7 = @bigint.BigInt::from_int(7)
  let c10 = @bigint.BigInt::from_int(10)

  let sb = StringBuilder::new(size_hint=count)
  let mut produced = 0
  while produced < count {
    if c4 * q + r - t < n * t {
      let d = n.to_int()
      sb.write_char((48 + d).unsafe_to_char())
      produced += 1
      let nr = c10 * (r - n * t)
      n = c10 * (c3 * q + r) / t - c10 * n
      q = q * c10
      r = nr
    } else {
      let nr = (c2 * q + r) * l
      let nn = (q * c7 * k + c2 + r * l) / (t * l)
      q = q * k
      t = t * l
      l = l + c2
      k = k + c1
      n = nn
      r = nr
    }
  }
  sb.to_string()
}

///|
fn main {
  let n = 10000
  let t0 = @bench.monotonic_clock_start()
  let digits = pidigits(n)
  let elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
  let prefix = digits[0:10].to_string()
  if prefix != "3141592653" {
    abort("bad prefix: " + prefix)
  }
  let suffix = digits[n - 20:n].to_string()
  println("pidigits(\{n}): first10=\{prefix} ... last20=\{suffix}")
  println("elapsed: \{@benchutil.fmt_fixed(elapsed, 4)} s")
}
