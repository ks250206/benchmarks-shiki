///|
fn collatz_sum(limit : Int) -> Int64 {
  let mut total = 0L
  for start in 1..<=limit {
    let mut n = start.to_int64()
    let mut steps = 0L
    while n > 1L {
      if (n & 1L) == 0L {
        n = n >> 1
      } else {
        n = 3L * n + 1L
      }
      steps += 1L
    }
    total += steps
  }
  total
}

///|
fn tak(x : Int, y : Int, z : Int) -> Int {
  if y < x {
    tak(tak(x - 1, y, z), tak(y - 1, z, x), tak(z - 1, x, y))
  } else {
    z
  }
}

///|
fn heat_1d(n : Int, steps : Int) -> Double {
  let a = FixedArray::make(n, 0.0)
  let b = FixedArray::make(n, 0.0)
  a[n / 2] = 1000.0
  for _ in 0..<steps {
    for i in 1..<(n - 1) {
      b[i] = 0.25 * a[i - 1] + 0.5 * a[i] + 0.25 * a[i + 1]
    }
    for i in 1..<(n - 1) {
      a[i] = 0.25 * b[i - 1] + 0.5 * b[i] + 0.25 * b[i + 1]
    }
  }
  a[n / 2]
}

///|
fn sieve_count(limit : Int) -> Int {
  let is_prime = FixedArray::make(limit + 1, true)
  is_prime[0] = false
  is_prime[1] = false
  let mut p = 2
  while p * p <= limit {
    if is_prime[p] {
      let mut m = p * p
      while m <= limit {
        is_prime[m] = false
        m += p
      }
    }
    p += 1
  }
  let mut count = 0
  for i in 2..<=limit {
    if is_prime[i] {
      count += 1
    }
  }
  count
}

///|
fn main {
  let c = collatz_sum(200000)
  let t = tak(24, 16, 8)
  let h = heat_1d(1000, 1000)
  let s = sieve_count(2000000)
  if t != 9 {
    abort("t != 9")
  }
  if s != 148933 {
    abort("s != 148933")
  }
  println("collatz_sum(200k)=\{c}")
  println("tak(24,16,8)=\{t}")
  println("heat_1d(1000,1000)=\{@benchutil.fmt_fixed(h, 6)}")
  println("sieve_count(2M)=\{s}")
}
