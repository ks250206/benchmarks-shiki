///|
const LCG_A : Int64 = 1103515245L

///|
const LCG_C : Int64 = 12345L

///|
const LCG_M : Int64 = 2147483647L

///|
const LCG_M_F : Double = 2147483647.0

///|
struct Rng {
  mut state : Int64
}

///|
fn Rng::new(seed : Int64) -> Rng {
  { state: seed & LCG_M }
}

///|
fn Rng::next_f64(self : Rng) -> Double {
  self.state = (self.state * LCG_A + LCG_C) & LCG_M
  self.state.to_double() / LCG_M_F
}

///|
fn rng_vec(n : Int, r : Rng) -> FixedArray[Double] {
  let v = FixedArray::make(n, 0.0)
  for i in 0..<n {
    v[i] = r.next_f64()
  }
  v
}

///|
fn rng_mat(m : Int, n : Int, r : Rng) -> FixedArray[FixedArray[Double]] {
  let mat = FixedArray::makei(m, fn(_) { rng_vec(n, r) })
  mat
}

///|
fn int_log2(n : Int) -> Int {
  let mut k = 1
  let mut log = 0
  while k < n {
    k = k * 2
    log += 1
  }
  log
}

///|
fn fft_bitreverse(n : Int, data : FixedArray[Double]) -> Unit {
  let mut j = 0
  for i in 0..<(n - 1) {
    let ii = i << 1
    let jj = j << 1
    let mut k = n >> 1
    if i < j {
      let tr = data[ii]
      let ti = data[ii + 1]
      data[ii] = data[jj]
      data[ii + 1] = data[jj + 1]
      data[jj] = tr
      data[jj + 1] = ti
    }
    while k <= j {
      j -= k
      k = k >> 1
    }
    j += k
  }
}

///|
fn fft_transform_internal(
  n : Int,
  data : FixedArray[Double],
  direction : Double,
) -> Unit {
  if n <= 1 {
    return
  }
  let logn = int_log2(n)
  fft_bitreverse(n, data)
  let mut dual = 1
  for _ in 0..<logn {
    let mut w_real = 1.0
    let mut w_imag = 0.0
    let theta = 2.0 * direction * @math.PI / (2.0 * dual.to_double())
    let s = @math.sin(theta)
    let t = @math.sin(theta / 2.0)
    let s2 = 2.0 * t * t
    let step = 2 * dual

    let mut b = 0
    while b < n {
      let i = 2 * b
      let j = 2 * (b + dual)
      let wd_real = data[j]
      let wd_imag = data[j + 1]
      data[j] = data[i] - wd_real
      data[j + 1] = data[i + 1] - wd_imag
      data[i] += wd_real
      data[i + 1] += wd_imag
      b += step
    }

    for a in 1..<dual {
      let tmp_real = w_real - s * w_imag - s2 * w_real
      let tmp_imag = w_imag + s * w_real - s2 * w_imag
      w_real = tmp_real
      w_imag = tmp_imag
      let mut b2 = 0
      while b2 < n {
        let i = 2 * (b2 + a)
        let j = 2 * (b2 + a + dual)
        let z1_real = data[j]
        let z1_imag = data[j + 1]
        let wd_real = w_real * z1_real - w_imag * z1_imag
        let wd_imag = w_real * z1_imag + w_imag * z1_real
        data[j] = data[i] - wd_real
        data[j + 1] = data[i + 1] - wd_imag
        data[i] += wd_real
        data[i + 1] += wd_imag
        b2 += step
      }
    }
    dual *= 2
  }
}

///|
fn bench_fft(n : Int, min_seconds : Double) -> Double {
  let x_init = rng_vec(2 * n, Rng::new(101010L))
  let x = FixedArray::makei(2 * n, fn(i) { x_init[i] })
  let mut cycles = 1
  let mut elapsed = 0.0
  while true {
    let t0 = @bench.monotonic_clock_start()
    for _ in 0..<cycles {
      fft_transform_internal(n, x, -1.0)
      fft_transform_internal(n, x, 1.0)
      let norm = 1.0 / n.to_double()
      for i in 0..<(2 * n) {
        x[i] *= norm
      }
    }
    elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
    if elapsed >= min_seconds {
      break
    }
    cycles *= 2
  }
  let mut diff = 0.0
  for i in 0..<(2 * n) {
    let d = x[i] - x_init[i]
    diff += d * d
  }
  let rms = (diff / (2 * n).to_double()).sqrt()
  if rms > 1.0e-10 {
    abort("FFT verification failed")
  }
  let nf = n.to_double()
  let flops = (5.0 * nf - 2.0) * int_log2(n).to_double() + 2.0 * (nf + 1.0)
  flops * cycles.to_double() / elapsed * 1.0e-6
}

///|
fn sor_execute(
  omega : Double,
  g : FixedArray[FixedArray[Double]],
  num_iterations : Int,
) -> Unit {
  let m = g.length()
  let n = g[0].length()
  let omega_over_four = omega * 0.25
  let one_minus_omega = 1.0 - omega
  let mm1 = m - 1
  let nm1 = n - 1
  for _ in 0..<num_iterations {
    for i in 1..<mm1 {
      let gi = g[i]
      let gim1 = g[i - 1]
      let gip1 = g[i + 1]
      for j in 1..<nm1 {
        gi[j] = omega_over_four * (gim1[j] + gip1[j] + gi[j - 1] + gi[j + 1]) +
          one_minus_omega * gi[j]
      }
    }
  }
}

///|
fn bench_sor(n : Int, min_seconds : Double) -> Double {
  let g = rng_mat(n, n, Rng::new(101010L))
  let mut cycles = 1
  let mut elapsed = 0.0
  while true {
    let t0 = @bench.monotonic_clock_start()
    sor_execute(1.25, g, cycles)
    elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
    if elapsed >= min_seconds {
      break
    }
    cycles *= 2
  }
  let nf = (n - 1).to_double()
  nf * nf * cycles.to_double() * 6.0 / elapsed * 1.0e-6
}

///|
fn montecarlo_integrate(num_samples : Int) -> Double {
  let mut state = 113L
  let mut under = 0
  for _ in 0..<num_samples {
    state = (state * LCG_A + LCG_C) & LCG_M
    let x = state.to_double() / LCG_M_F
    state = (state * LCG_A + LCG_C) & LCG_M
    let y = state.to_double() / LCG_M_F
    if x * x + y * y <= 1.0 {
      under += 1
    }
  }
  under.to_double() / num_samples.to_double() * 4.0
}

///|
fn bench_montecarlo(min_seconds : Double) -> Double {
  let mut cycles = 1024
  let mut elapsed = 0.0
  let mut pi_est = 0.0
  while true {
    let t0 = @bench.monotonic_clock_start()
    pi_est = montecarlo_integrate(cycles)
    elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
    if elapsed >= min_seconds {
      break
    }
    cycles *= 2
  }
  if (pi_est - @math.PI).abs() > 0.1 {
    abort("MonteCarlo verification failed")
  }
  cycles.to_double() * 4.0 / elapsed * 1.0e-6
}

///|
fn sparse_matmul(
  y : FixedArray[Double],
  val : FixedArray[Double],
  row : FixedArray[Int],
  col : FixedArray[Int],
  x : FixedArray[Double],
  num_iterations : Int,
) -> Unit {
  let m = row.length() - 1
  for _ in 0..<num_iterations {
    for r in 0..<m {
      let mut sum = 0.0
      let row_r = row[r]
      let row_rp1 = row[r + 1]
      for i in row_r..<row_rp1 {
        sum += x[col[i]] * val[i]
      }
      y[r] = sum
    }
  }
}

///|
fn bench_sparse(n : Int, nz : Int, min_seconds : Double) -> Double {
  let r = Rng::new(101010L)
  let x = rng_vec(n, r)
  let y = FixedArray::make(n, 0.0)
  let nr = nz / n
  let anz = nr * n
  let val = rng_vec(anz, r)
  let col = FixedArray::make(anz, 0)
  let row = FixedArray::make(n + 1, 0)
  for i in 0..<n {
    let rowr = row[i]
    row[i + 1] = rowr + nr
    let step = if nr > 0 && i / nr >= 1 { i / nr } else { 1 }
    for j in 0..<nr {
      col[rowr + j] = j * step % n
    }
  }
  let mut cycles = 1
  let mut elapsed = 0.0
  while true {
    let t0 = @bench.monotonic_clock_start()
    sparse_matmul(y, val, row, col, x, cycles)
    elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
    if elapsed >= min_seconds {
      break
    }
    cycles *= 2
  }
  anz.to_double() * 2.0 * cycles.to_double() / elapsed * 1.0e-6
}

///|
fn lu_factor(a : FixedArray[FixedArray[Double]]) -> Unit {
  let m = a.length()
  let n = a[0].length()
  let min_mn = if m < n { m } else { n }
  let pivot = FixedArray::make(min_mn, 0)
  for j in 0..<min_mn {
    let mut jp = j
    let mut t = a[j][j].abs()
    for i in (j + 1)..<m {
      let ab = a[i][j].abs()
      if ab > t {
        jp = i
        t = ab
      }
    }
    pivot[j] = jp
    if a[jp][j] == 0.0 {
      return
    }
    if jp != j {
      let tmp = a[j]
      a[j] = a[jp]
      a[jp] = tmp
    }
    if j < m - 1 {
      let recp = 1.0 / a[j][j]
      for k in (j + 1)..<m {
        a[k][j] *= recp
      }
    }
    if j < min_mn - 1 {
      let aj = a[j]
      for ii in (j + 1)..<m {
        let aii = a[ii]
        let aii_j = aii[j]
        for jj in (j + 1)..<n {
          aii[jj] -= aii_j * aj[jj]
        }
      }
    }
  }
}

///|
fn copy_mat(
  a : FixedArray[FixedArray[Double]],
) -> FixedArray[FixedArray[Double]] {
  FixedArray::makei(a.length(), fn(i) {
    let row = a[i]
    FixedArray::makei(row.length(), fn(j) { row[j] })
  })
}

///|
fn bench_lu(n : Int, min_seconds : Double) -> Double {
  let a = rng_mat(n, n, Rng::new(101010L))
  let mut cycles = 1
  let mut elapsed = 0.0
  let mut last_lu = a
  while true {
    let t0 = @bench.monotonic_clock_start()
    for _ in 0..<cycles {
      let copy = copy_mat(a)
      lu_factor(copy)
      last_lu = copy
    }
    elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
    if elapsed >= min_seconds {
      break
    }
    cycles *= 2
  }
  if last_lu[0][0].is_nan() || last_lu[0][0].is_inf() {
    abort("LU verification failed")
  }
  let nf = n.to_double()
  2.0 / 3.0 * nf * nf * nf * cycles.to_double() / elapsed * 1.0e-6
}

///|
fn main {
  let min_seconds = 1.0
  let fft_m = bench_fft(1024, min_seconds)
  let sor_m = bench_sor(100, min_seconds)
  let mc_m = bench_montecarlo(min_seconds)
  let sparse_m = bench_sparse(1000, 5000, min_seconds)
  let lu_m = bench_lu(100, min_seconds)
  let composite = (fft_m + sor_m + mc_m + sparse_m + lu_m) / 5.0

  println("SciMark 2.0 (MoonBit)")
  println("Composite Score:       \{@benchutil.fmt_fixed(composite, 2)} MFLOPS")
  println("FFT (1024):            \{@benchutil.fmt_fixed(fft_m, 2)} MFLOPS")
  println("SOR (100x100):         \{@benchutil.fmt_fixed(sor_m, 2)} MFLOPS")
  println("MonteCarlo:            \{@benchutil.fmt_fixed(mc_m, 2)} MFLOPS")
  println("Sparse matmult (1000): \{@benchutil.fmt_fixed(sparse_m, 2)} MFLOPS")
  println("LU (100x100):          \{@benchutil.fmt_fixed(lu_m, 2)} MFLOPS")
}
