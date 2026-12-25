///|
const OP_LEAF : Int = 0

///|
const OP_LINEAR : Int = 1

///|
const OP_MUL : Int = 2

///|
const OP_DIV : Int = 3

///|
const OP_RECIP : Int = 4

///|
const OP_EXP : Int = 5

///|
const OP_LOG : Int = 6

///|
const OP_SIN : Int = 7

///|
const OP_COS : Int = 8

///|
const OP_SQRT : Int = 9

///|
const OP_TANH : Int = 10

///|
struct Tape {
  op : Array[Int]
  a : Array[Int]
  da : Array[Double]
  b : Array[Int]
  db : Array[Double]
  val : Array[Double]
}

///|
fn Tape::new() -> Tape {
  {
    op: Array::new(capacity=16384),
    a: Array::new(capacity=16384),
    da: Array::new(capacity=16384),
    b: Array::new(capacity=16384),
    db: Array::new(capacity=16384),
    val: Array::new(capacity=16384),
  }
}

///|
struct Var {
  t : Tape?
  i : Int
  v : Double
}

///|
fn Tape::push(
  self : Tape,
  val : Double,
  op : Int,
  a : Int,
  da : Double,
  b : Int,
  db : Double,
) -> Var {
  let idx = self.op.length()
  self.op.push(op)
  self.a.push(a)
  self.da.push(da)
  self.b.push(b)
  self.db.push(db)
  self.val.push(val)
  { t: Some(self), i: idx, v: val }
}

///|
fn Tape::leaf(self : Tape, val : Double) -> Var {
  self.push(val, OP_LEAF, -1, 0.0, -1, 0.0)
}

///|
fn is_finite(x : Double) -> Bool {
  !x.is_nan() && !x.is_inf()
}

///|
trait Scalar {
  from_f64(Double) -> Self
  s_add(Self, Self) -> Self
  s_sub(Self, Self) -> Self
  s_mul(Self, Self) -> Self
  s_div(Self, Self) -> Self
  s_neg(Self) -> Self
  s_gt(Self, Self) -> Bool
  s_exp(Self) -> Self
  s_ln(Self) -> Self
  s_sin(Self) -> Self
  s_cos(Self) -> Self
  s_sqrt(Self) -> Self
  s_tanh(Self) -> Self
}

///|
impl Scalar for Double with from_f64(x) {
  x
}

///|
impl Scalar for Double with s_add(a, b) {
  a + b
}

///|
impl Scalar for Double with s_sub(a, b) {
  a - b
}

///|
impl Scalar for Double with s_mul(a, b) {
  a * b
}

///|
impl Scalar for Double with s_div(a, b) {
  a / b
}

///|
impl Scalar for Double with s_neg(a) {
  -a
}

///|
impl Scalar for Double with s_gt(a, b) {
  a > b
}

///|
impl Scalar for Double with s_exp(x) {
  @math.exp(x)
}

///|
impl Scalar for Double with s_ln(x) {
  @math.ln(x)
}

///|
impl Scalar for Double with s_sin(x) {
  @math.sin(x)
}

///|
impl Scalar for Double with s_cos(x) {
  @math.cos(x)
}

///|
impl Scalar for Double with s_sqrt(x) {
  x.sqrt()
}

///|
impl Scalar for Double with s_tanh(x) {
  @math.tanh(x)
}

///|
impl Scalar for Var with from_f64(x) {
  { t: None, i: -1, v: x }
}

///|
impl Scalar for Var with s_add(a, b) {
  match (a.t, b.t) {
    (Some(t), Some(_)) => t.push(a.v + b.v, OP_LINEAR, a.i, 1.0, b.i, 1.0)
    (Some(t), None) => t.push(a.v + b.v, OP_LINEAR, a.i, 1.0, -1, 0.0)
    (None, Some(t)) => t.push(a.v + b.v, OP_LINEAR, b.i, 1.0, -1, 0.0)
    (None, None) => { t: None, i: -1, v: a.v + b.v }
  }
}

///|
impl Scalar for Var with s_sub(a, b) {
  match (a.t, b.t) {
    (Some(t), Some(_)) => t.push(a.v - b.v, OP_LINEAR, a.i, 1.0, b.i, -1.0)
    (Some(t), None) => t.push(a.v - b.v, OP_LINEAR, a.i, 1.0, -1, 0.0)
    (None, Some(t)) => t.push(a.v - b.v, OP_LINEAR, b.i, -1.0, -1, 0.0)
    (None, None) => { t: None, i: -1, v: a.v - b.v }
  }
}

///|
impl Scalar for Var with s_mul(a, b) {
  match (a.t, b.t) {
    (Some(t), Some(_)) => t.push(a.v * b.v, OP_MUL, a.i, b.v, b.i, a.v)
    (Some(t), None) => t.push(a.v * b.v, OP_LINEAR, a.i, b.v, -1, 0.0)
    (None, Some(t)) => t.push(a.v * b.v, OP_LINEAR, b.i, a.v, -1, 0.0)
    (None, None) => { t: None, i: -1, v: a.v * b.v }
  }
}

///|
impl Scalar for Var with s_div(a, b) {
  match (a.t, b.t) {
    (Some(t), Some(_)) => {
      let q = a.v / b.v
      t.push(q, OP_DIV, a.i, 1.0 / b.v, b.i, -q / b.v)
    }
    (Some(t), None) => t.push(a.v / b.v, OP_LINEAR, a.i, 1.0 / b.v, -1, 0.0)
    (None, Some(t)) => {
      let y = a.v / b.v
      t.push(y, OP_RECIP, b.i, -y / b.v, -1, 0.0)
    }
    (None, None) => { t: None, i: -1, v: a.v / b.v }
  }
}

///|
impl Scalar for Var with s_neg(a) {
  match a.t {
    Some(t) => t.push(-a.v, OP_LINEAR, a.i, -1.0, -1, 0.0)
    None => { t: None, i: -1, v: -a.v }
  }
}

///|
impl Scalar for Var with s_gt(a, b) {
  a.v > b.v
}

///|
impl Scalar for Var with s_exp(x) {
  let y = @math.exp(x.v)
  match x.t {
    Some(t) => t.push(y, OP_EXP, x.i, y, -1, 0.0)
    None => { t: None, i: -1, v: y }
  }
}

///|
impl Scalar for Var with s_ln(x) {
  let y = @math.ln(x.v)
  match x.t {
    Some(t) => t.push(y, OP_LOG, x.i, 1.0 / x.v, -1, 0.0)
    None => { t: None, i: -1, v: y }
  }
}

///|
impl Scalar for Var with s_sin(x) {
  let y = @math.sin(x.v)
  match x.t {
    Some(t) => t.push(y, OP_SIN, x.i, @math.cos(x.v), -1, 0.0)
    None => { t: None, i: -1, v: y }
  }
}

///|
impl Scalar for Var with s_cos(x) {
  let y = @math.cos(x.v)
  match x.t {
    Some(t) => t.push(y, OP_COS, x.i, -@math.sin(x.v), -1, 0.0)
    None => { t: None, i: -1, v: y }
  }
}

///|
impl Scalar for Var with s_sqrt(x) {
  let y = x.v.sqrt()
  match x.t {
    Some(t) => t.push(y, OP_SQRT, x.i, 0.5 / y, -1, 0.0)
    None => { t: None, i: -1, v: y }
  }
}

///|
impl Scalar for Var with s_tanh(x) {
  let y = @math.tanh(x.v)
  match x.t {
    Some(t) => t.push(y, OP_TANH, x.i, 1.0 - y * y, -1, 0.0)
    None => { t: None, i: -1, v: y }
  }
}

///|
fn record(
  f : (FixedArray[Var]) -> Var,
  p : FixedArray[Double],
) -> (Tape, Var) {
  let t = Tape::new()
  let xs = FixedArray::makei(p.length(), fn(i) { t.leaf(p[i]) })
  let mut y = f(xs)
  match y.t {
    None => y = t.leaf(y.v)
    Some(_) => ()
  }
  (t, y)
}

///|
fn all_finite(xs : FixedArray[Double]) -> Bool {
  for i in 0..<xs.length() {
    if !is_finite(xs[i]) {
      return false
    }
  }
  true
}

///|
fn value_and_grad(
  f : (FixedArray[Var]) -> Var,
  p : FixedArray[Double],
) -> (Double, FixedArray[Double]) {
  let (t, y) = record(f, p)
  let n = t.op.length()
  let adj = FixedArray::make(n, 0.0)
  adj[y.i] = 1.0
  for i = y.i; i >= 0; i = i - 1 {
    let a = t.a[i]
    if a < 0 {
      continue
    }
    let g = adj[i]
    adj[a] += g * t.da[i]
    let b = t.b[i]
    if b >= 0 {
      adj[b] += g * t.db[i]
    }
  }
  let grad = FixedArray::makei(p.length(), fn(i) { adj[i] })
  if !is_finite(y.v) || !all_finite(grad) {
    abort("value_and_grad: non-finite result")
  }
  (y.v, grad)
}

///|
fn hvp(
  f : (FixedArray[Var]) -> Var,
  p : FixedArray[Double],
  v : FixedArray[Double],
) -> FixedArray[Double] {
  if v.length() != p.length() {
    abort("hvp: length mismatch")
  }
  let (t, y) = record(f, p)
  let n = t.op.length()
  let tan = FixedArray::make(n, 0.0)
  for i in 0..<p.length() {
    tan[i] = v[i]
  }
  for i in p.length()..<n {
    let a = t.a[i]
    if a < 0 {
      continue
    }
    let mut d = t.da[i] * tan[a]
    let b = t.b[i]
    if b >= 0 {
      d += t.db[i] * tan[b]
    }
    tan[i] = d
  }

  let adj = FixedArray::make(n, 0.0)
  let adj_dot = FixedArray::make(n, 0.0)
  adj[y.i] = 1.0
  for i = y.i; i >= 0; i = i - 1 {
    let a = t.a[i]
    if a < 0 {
      continue
    }
    let op = t.op[i]
    let b = t.b[i]
    let da = t.da[i]
    let db = t.db[i]
    let val = t.val[i]
    let mut dda = 0.0
    let mut ddb = 0.0
    if op == OP_MUL {
      dda = tan[b]
      ddb = tan[a]
    } else if op == OP_DIV {
      let vb = t.val[b]
      dda = -tan[b] / (vb * vb)
      ddb = -tan[i] / vb + val * tan[b] / (vb * vb)
    } else if op == OP_RECIP {
      let xv = t.val[a]
      dda = -tan[i] / xv + val * tan[a] / (xv * xv)
    } else if op == OP_EXP {
      dda = tan[i]
    } else if op == OP_LOG {
      let xv = t.val[a]
      dda = -tan[a] / (xv * xv)
    } else if op == OP_SIN || op == OP_COS {
      dda = -val * tan[a]
    } else if op == OP_SQRT {
      dda = -0.5 * tan[i] / (val * val)
    } else if op == OP_TANH {
      dda = -2.0 * val * tan[i]
    }
    let g = adj[i]
    let gd = adj_dot[i]
    adj[a] += g * da
    adj_dot[a] += gd * da + g * dda
    if b >= 0 {
      adj[b] += g * db
      adj_dot[b] += gd * db + g * ddb
    }
  }
  let hv = FixedArray::makei(p.length(), fn(i) { adj_dot[i] })
  if !all_finite(hv) {
    abort("hvp: non-finite result")
  }
  hv
}

///|
const MASK31 : Int64 = 2147483647L

///|
const MASK31_F : Double = 2147483647.0

///|
fn lcg(state : Int64) -> Int64 {
  (state * 1103515245L + 12345L) & MASK31
}

///|
fn make_vec(n : Int, seed : Int64, scale : Double) -> FixedArray[Double] {
  let mut s = seed
  let v = FixedArray::make(n, 0.0)
  for i in 0..<n {
    s = lcg(s)
    v[i] = (s.to_double() / MASK31_F - 0.5) * 2.0 * scale
  }
  v
}

///|
fn[T : Scalar] sigmoid(x : T) -> T {
  let one = T::from_f64(1.0)
  one.s_div(one.s_add(x.s_neg().s_exp()))
}

///|
fn[T : Scalar] logsumexp(xs : FixedArray[T]) -> T {
  let mut mx = xs[0]
  for i in 1..<xs.length() {
    if xs[i].s_gt(mx) {
      mx = xs[i]
    }
  }
  let mut total = T::from_f64(0.0)
  for i in 0..<xs.length() {
    total = total.s_add(xs[i].s_sub(mx).s_exp())
  }
  mx.s_add(total.s_ln())
}

///|
fn[T : Scalar] gmm_objective(
  params : FixedArray[T],
  x_data : FixedArray[Double],
  k : Int,
  d : Int,
  n : Int,
) -> T {
  let tri = d * (d - 1) / 2
  let off_means = k
  let off_q = off_means + k * d
  let off_l = off_q + k * d
  let zero = T::from_f64(0.0)
  let half = T::from_f64(0.5)

  let sum_q = FixedArray::make(k, zero)
  for c in 0..<k {
    let mut sq = zero
    for j in 0..<d {
      sq = sq.s_add(params[off_q + c * d + j])
    }
    sum_q[c] = sq
  }

  let mut slse = zero
  let main_terms = FixedArray::make(k, zero)
  let xcentered = FixedArray::make(d, zero)
  let qx = FixedArray::make(d, zero)
  for i in 0..<n {
    for c in 0..<k {
      for j in 0..<d {
        xcentered[j] = T::from_f64(x_data[i * d + j]).s_sub(
          params[off_means + c * d + j],
        )
      }
      for j in 0..<d {
        qx[j] = params[off_q + c * d + j].s_exp().s_mul(xcentered[j])
      }
      let mut l_idx = off_l + c * tri
      for col in 0..<d {
        for row in (col + 1)..<d {
          qx[row] = qx[row].s_add(params[l_idx].s_mul(xcentered[col]))
          l_idx += 1
        }
      }
      let mut sqnorm = zero
      for j in 0..<d {
        sqnorm = sqnorm.s_add(qx[j].s_mul(qx[j]))
      }
      main_terms[c] = params[c].s_add(sum_q[c]).s_sub(half.s_mul(sqnorm))
    }
    slse = slse.s_add(logsumexp(main_terms))
  }

  let alphas = FixedArray::makei(k, fn(c) { params[c] })
  let lse_alphas = logsumexp(alphas)

  let mut wishart = zero
  for c in 0..<k {
    let mut frob = zero
    for j in 0..<d {
      let eq = params[off_q + c * d + j].s_exp()
      frob = frob.s_add(eq.s_mul(eq))
    }
    for t in 0..<tri {
      let lv = params[off_l + c * tri + t]
      frob = frob.s_add(lv.s_mul(lv))
    }
    wishart = wishart.s_add(half.s_mul(frob))
  }

  slse.s_sub(T::from_f64(n.to_double()).s_mul(lse_alphas)).s_add(wishart)
}

///|
fn[T : Scalar] rodrigues_rotate(
  rot0 : T,
  rot1 : T,
  rot2 : T,
  pt0 : T,
  pt1 : T,
  pt2 : T,
) -> (T, T, T) {
  let sqtheta = rot0
    .s_mul(rot0)
    .s_add(rot1.s_mul(rot1))
    .s_add(rot2.s_mul(rot2))
  if sqtheta.s_gt(T::from_f64(1.0e-12)) {
    let one = T::from_f64(1.0)
    let theta = sqtheta.s_sqrt()
    let costheta = theta.s_cos()
    let sintheta = theta.s_sin()
    let inv_theta = one.s_div(theta)
    let w0 = rot0.s_mul(inv_theta)
    let w1 = rot1.s_mul(inv_theta)
    let w2 = rot2.s_mul(inv_theta)
    let c0 = w1.s_mul(pt2).s_sub(w2.s_mul(pt1))
    let c1 = w2.s_mul(pt0).s_sub(w0.s_mul(pt2))
    let c2 = w0.s_mul(pt1).s_sub(w1.s_mul(pt0))
    let dot = w0
      .s_mul(pt0)
      .s_add(w1.s_mul(pt1))
      .s_add(w2.s_mul(pt2))
      .s_mul(one.s_sub(costheta))
    (
      pt0.s_mul(costheta).s_add(c0.s_mul(sintheta)).s_add(w0.s_mul(dot)),
      pt1.s_mul(costheta).s_add(c1.s_mul(sintheta)).s_add(w1.s_mul(dot)),
      pt2.s_mul(costheta).s_add(c2.s_mul(sintheta)).s_add(w2.s_mul(dot)),
    )
  } else {
    (
      pt0.s_add(rot1.s_mul(pt2).s_sub(rot2.s_mul(pt1))),
      pt1.s_add(rot2.s_mul(pt0).s_sub(rot0.s_mul(pt2))),
      pt2.s_add(rot0.s_mul(pt1).s_sub(rot1.s_mul(pt0))),
    )
  }
}

///|
fn[T : Scalar] ba_objective(
  params : FixedArray[T],
  obs_cam : FixedArray[Int],
  obs_pt : FixedArray[Int],
  obs_uv : FixedArray[Double],
  n_cams : Int,
  n_pts : Int,
) -> T {
  let off_pts = n_cams * 11
  let off_w = off_pts + n_pts * 3
  let n_obs = obs_cam.length()
  let one = T::from_f64(1.0)
  let mut total = T::from_f64(0.0)
  for i in 0..<n_obs {
    let ci = obs_cam[i] * 11
    let pi = off_pts + obs_pt[i] * 3
    let w = params[off_w + i]

    let (x0, x1, x2) = rodrigues_rotate(
      params[ci],
      params[ci + 1],
      params[ci + 2],
      params[pi].s_sub(params[ci + 3]),
      params[pi + 1].s_sub(params[ci + 4]),
      params[pi + 2].s_sub(params[ci + 5]),
    )
    let inv_z = one.s_div(x2)
    let px = x0.s_mul(inv_z)
    let py = x1.s_mul(inv_z)
    let r2 = px.s_mul(px).s_add(py.s_mul(py))
    let dist = one
      .s_add(params[ci + 9].s_mul(r2))
      .s_add(params[ci + 10].s_mul(r2).s_mul(r2))
    let f = params[ci + 6]
    let u = f.s_mul(dist).s_mul(px).s_add(params[ci + 7])
    let v = f.s_mul(dist).s_mul(py).s_add(params[ci + 8])

    let du = w.s_mul(u.s_sub(T::from_f64(obs_uv[i * 2])))
    let dv = w.s_mul(v.s_sub(T::from_f64(obs_uv[i * 2 + 1])))
    let reg = one.s_sub(w.s_mul(w))
    total = total.s_add(
      du.s_mul(du).s_add(dv.s_mul(dv)).s_add(reg.s_mul(reg)),
    )
  }
  total
}

///|
fn[T : Scalar] lstm_objective(
  params : FixedArray[T],
  seq : FixedArray[Double],
  layers : Int,
  h_dim : Int,
  seq_len : Int,
) -> T {
  let layer_stride = 8 * h_dim
  let off_extra = layers * layer_stride
  let zero = T::from_f64(0.0)
  let hidden = FixedArray::make(layers * h_dim, zero)
  let cell = FixedArray::make(layers * h_dim, zero)
  let mut total_loss = zero

  for t in 0..<(seq_len - 1) {
    let mut inp = FixedArray::makei(h_dim, fn(j) {
      T::from_f64(seq[t * h_dim + j]).s_mul(params[off_extra + j])
    })

    for l in 0..<layers {
      let base = l * layer_stride
      let h_off = l * h_dim
      let next_h = FixedArray::make(h_dim, zero)
      for j in 0..<h_dim {
        let fg = sigmoid(
          inp[j].s_mul(params[base + j]).s_add(params[base + 4 * h_dim + j]),
        )
        let ig = sigmoid(
          hidden[h_off + j]
            .s_mul(params[base + h_dim + j])
            .s_add(params[base + 5 * h_dim + j]),
        )
        let og = sigmoid(
          inp[j]
            .s_mul(params[base + 2 * h_dim + j])
            .s_add(params[base + 6 * h_dim + j]),
        )
        let cg = hidden[h_off + j]
          .s_mul(params[base + 3 * h_dim + j])
          .s_add(params[base + 7 * h_dim + j])
          .s_tanh()
        let nc = cell[h_off + j].s_mul(fg).s_add(ig.s_mul(cg))
        let nh = og.s_mul(nc.s_tanh())
        cell[h_off + j] = nc
        hidden[h_off + j] = nh
        next_h[j] = nh
      }
      inp = next_h
    }

    let logits = FixedArray::makei(h_dim, fn(j) {
      inp[j]
        .s_mul(params[off_extra + h_dim + j])
        .s_add(params[off_extra + 2 * h_dim + j])
    })
    let lse = logsumexp(logits)
    for j in 0..<h_dim {
      let target = T::from_f64(seq[(t + 1) * h_dim + j])
      total_loss = total_loss.s_add(target.s_mul(lse.s_sub(logits[j])))
    }
  }
  total_loss.s_div(T::from_f64(((seq_len - 1) * h_dim).to_double()))
}

///|
fn check_grad(
  p : FixedArray[Double],
  grad : FixedArray[Double],
  f_primal : (FixedArray[Double]) -> Double,
  check_dims : Int,
) -> Double {
  let eps = 1.0e-6
  let n = if check_dims < p.length() { check_dims } else { p.length() }
  let mut max_err = 0.0
  let p_work = FixedArray::makei(p.length(), fn(i) { p[i] })
  for i in 0..<n {
    let orig = p[i]
    p_work[i] = orig + eps
    let fp = f_primal(p_work)
    p_work[i] = orig - eps
    let fm = f_primal(p_work)
    p_work[i] = orig
    let fd = (fp - fm) / (2.0 * eps)
    let err = (grad[i] - fd).abs()
    if err > max_err {
      max_err = err
    }
  }
  if max_err > 1.0e-4 {
    abort("gradient check failed: max_err=" + max_err.to_string())
  }
  max_err
}

///|
fn run_ad_bench(
  name : String,
  params : FixedArray[Double],
  v : FixedArray[Double],
  f_primal : (FixedArray[Double]) -> Double,
  f_var : (FixedArray[Var]) -> Var,
  iters : Int,
  run_hvp : Bool,
) -> Unit {
  let (val, g) = value_and_grad(f_var, params)
  let max_err = check_grad(params, g, f_primal, 8)

  let t0 = @bench.monotonic_clock_start()
  let mut acc = 0.0
  for _ in 0..<iters {
    acc += f_primal(params)
  }
  let primal_ms = @bench.monotonic_clock_end(t0) / 1000.0 / iters.to_double()

  let t1 = @bench.monotonic_clock_start()
  for _ in 0..<iters {
    let (_, gi) = value_and_grad(f_var, params)
    acc += gi[0]
  }
  let grad_ms = @bench.monotonic_clock_end(t1) / 1000.0 / iters.to_double()
  let ratio = if primal_ms > 0.0 { grad_ms / primal_ms } else { 0.0 }

  let mut line = "\{name} (dim=\{params.length()}): primal=\{@benchutil.fmt_fixed(primal_ms, 3)}ms, grad=\{@benchutil.fmt_fixed(grad_ms, 3)}ms (\{@benchutil.fmt_fixed(ratio, 2)}x), max_fd_err=\{max_err}, f=\{@benchutil.fmt_fixed(val, 4)}"

  if run_hvp {
    let t2 = @bench.monotonic_clock_start()
    let hv = hvp(f_var, params, v)
    let hvp_ms = @bench.monotonic_clock_end(t2) / 1000.0
    line = line +
      ", hvp=\{@benchutil.fmt_fixed(hvp_ms, 3)}ms (hv[0]=\{@benchutil.fmt_fixed(hv[0], 4)})"
  }
  ignore(acc)
  println(line)
}

///|
fn main {
  println("ADBench Subset (MoonBit Reverse AD + HVP)")

  let gmm_k = 5
  let gmm_d = 4
  let gmm_n = 32
  let gmm_dim = gmm_k + gmm_k * gmm_d * 2 + gmm_k * (gmm_d * (gmm_d - 1) / 2)
  let gmm_params = make_vec(gmm_dim, 101L, 0.3)
  let gmm_v = make_vec(gmm_dim, 102L, 0.5)
  let gmm_x = make_vec(gmm_n * gmm_d, 103L, 1.0)
  run_ad_bench(
    "GMM (K=5, D=4, N=32)",
    gmm_params,
    gmm_v,
    fn(p) { gmm_objective(p, gmm_x, gmm_k, gmm_d, gmm_n) },
    fn(p) { gmm_objective(p, gmm_x, gmm_k, gmm_d, gmm_n) },
    5,
    true,
  )

  let n_cams = 4
  let n_pts = 12
  let n_obs = 32
  let ba_dim = n_cams * 11 + n_pts * 3 + n_obs
  let ba_params = make_vec(ba_dim, 201L, 0.2)
  for c in 0..<n_cams {
    ba_params[c * 11 + 5] = -5.0
    ba_params[c * 11 + 6] = 1.5
  }
  for p_i in 0..<n_pts {
    ba_params[n_cams * 11 + p_i * 3 + 2] = 3.0 + p_i.to_double() * 0.1
  }
  let ba_v = make_vec(ba_dim, 202L, 0.5)
  let obs_cam = FixedArray::makei(n_obs, fn(i) { i % n_cams })
  let obs_pt = FixedArray::makei(n_obs, fn(i) { i % n_pts })
  let obs_uv = make_vec(n_obs * 2, 203L, 0.5)
  run_ad_bench(
    "BA (cams=4, pts=12, obs=32)",
    ba_params,
    ba_v,
    fn(p) { ba_objective(p, obs_cam, obs_pt, obs_uv, n_cams, n_pts) },
    fn(p) { ba_objective(p, obs_cam, obs_pt, obs_uv, n_cams, n_pts) },
    5,
    true,
  )

  let layers = 2
  let h_dim = 16
  let seq_len = 16
  let lstm_dim = layers * 8 * h_dim + 3 * h_dim
  let lstm_params = make_vec(lstm_dim, 301L, 0.4)
  let lstm_v = make_vec(lstm_dim, 302L, 0.5)
  let lstm_seq = make_vec(seq_len * h_dim, 303L, 0.5)
  run_ad_bench(
    "LSTM (L=2, H=16, T=16)",
    lstm_params,
    lstm_v,
    fn(p) { lstm_objective(p, lstm_seq, layers, h_dim, seq_len) },
    fn(p) { lstm_objective(p, lstm_seq, layers, h_dim, seq_len) },
    5,
    false,
  )
}
