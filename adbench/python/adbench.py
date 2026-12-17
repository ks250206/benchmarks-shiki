#!/usr/bin/env python3
"""Python reference implementation of ``adbench/adbench.shiki``.

ADBench subset (https://github.com/microsoft/ADBench):
  1. GMM  (Gaussian Mixture Model negative log-likelihood + Wishart prior)
  2. BA   (Bundle Adjustment: Rodrigues rotation + radial distortion + Zach robustifier)
  3. LSTM (2-layer Long Short-Term Memory sequence negative log-likelihood)

Python has no automatic differentiation in its standard library, so this file
implements a small tape-based reverse-mode AD with operator overloading:

* Every arithmetic operation or elementary function applied to a ``Var``
  appends one node to its ``Tape``: the operation kind, up to two parent node
  indices, the local partial derivatives with respect to them, and the value.
  ``value_and_grad`` evaluates the objective once on ``Var`` inputs and runs a
  single backward sweep that accumulates adjoints.
* ``hvp`` computes an exact Hessian-vector product, forward-over-reverse, from
  one evaluation: a forward sweep over the recorded tape propagates tangents
  seeded with the direction ``v``, then a reverse sweep propagates dual
  adjoints (adjoint, adjoint tangent). The tangent of each local partial is
  derived from the node's operation kind; the adjoint tangents of the inputs
  are ``H @ v``.

Each objective is written once against a small math namespace ``M``: the
primal timing and the finite-difference check run it on plain floats with
``math`` functions, the gradient and HVP run it on ``Var`` values.
Gradients are verified against central finite differences.

Runs on CPython 3.9+ and PyPy 3.9; standard library only.
"""

from __future__ import annotations

import math
import sys
import time
from decimal import Decimal
from types import SimpleNamespace

# ---------------------------------------------------------------------------
# Tape-based reverse-mode AD
# ---------------------------------------------------------------------------

# Operation kinds. The kind tells the HVP sweep how a node's local partial
# derivatives change along the tangent direction.
LEAF = 0  # input or constant: no parents
LINEAR = 1  # constant partials: add, sub, neg, scaling by a constant
MUL = 2  # a * b
DIV = 3  # a / b
RECIP = 4  # c / a for a constant c
EXP = 5
LOG = 6
SIN = 7
COS = 8
SQRT = 9
TANH = 10


class ADError(Exception):
    pass


class Tape:
    """Records one function evaluation as nodes (op, a, da, b, db, value)."""

    __slots__ = ("nodes",)

    def __init__(self):
        self.nodes = []

    def push(self, val, op, a, da, b, db):
        nodes = self.nodes
        nodes.append((op, a, da, b, db, val))
        return Var(self, len(nodes) - 1, val)

    def leaf(self, val):
        return self.push(val, LEAF, -1, 0.0, -1, 0.0)


class Var:
    """A value recorded on a Tape; arithmetic on it records new nodes."""

    __slots__ = ("t", "i", "v")

    def __init__(self, t, i, v):
        self.t = t
        self.i = i
        self.v = v

    def __add__(self, o):
        if type(o) is Var:
            return self.t.push(self.v + o.v, LINEAR, self.i, 1.0, o.i, 1.0)
        return self.t.push(self.v + o, LINEAR, self.i, 1.0, -1, 0.0)

    def __radd__(self, c):
        return self.t.push(c + self.v, LINEAR, self.i, 1.0, -1, 0.0)

    def __sub__(self, o):
        if type(o) is Var:
            return self.t.push(self.v - o.v, LINEAR, self.i, 1.0, o.i, -1.0)
        return self.t.push(self.v - o, LINEAR, self.i, 1.0, -1, 0.0)

    def __rsub__(self, c):
        return self.t.push(c - self.v, LINEAR, self.i, -1.0, -1, 0.0)

    def __mul__(self, o):
        if type(o) is Var:
            return self.t.push(self.v * o.v, MUL, self.i, o.v, o.i, self.v)
        return self.t.push(self.v * o, LINEAR, self.i, o, -1, 0.0)

    def __rmul__(self, c):
        return self.t.push(c * self.v, LINEAR, self.i, c, -1, 0.0)

    def __truediv__(self, o):
        if type(o) is Var:
            q = self.v / o.v
            return self.t.push(q, DIV, self.i, 1.0 / o.v, o.i, -q / o.v)
        return self.t.push(self.v / o, LINEAR, self.i, 1.0 / o, -1, 0.0)

    def __rtruediv__(self, c):
        y = c / self.v
        return self.t.push(y, RECIP, self.i, -y / self.v, -1, 0.0)

    def __neg__(self):
        return self.t.push(-self.v, LINEAR, self.i, -1.0, -1, 0.0)

    def __gt__(self, o):
        return self.v > (o.v if type(o) is Var else o)

    def __lt__(self, o):
        return self.v < (o.v if type(o) is Var else o)

    def exp(self):
        y = math.exp(self.v)
        return self.t.push(y, EXP, self.i, y, -1, 0.0)

    def ln(self):
        return self.t.push(math.log(self.v), LOG, self.i, 1.0 / self.v, -1, 0.0)

    def sin(self):
        return self.t.push(math.sin(self.v), SIN, self.i, math.cos(self.v), -1, 0.0)

    def cos(self):
        return self.t.push(math.cos(self.v), COS, self.i, -math.sin(self.v), -1, 0.0)

    def sqrt(self):
        y = math.sqrt(self.v)
        return self.t.push(y, SQRT, self.i, 0.5 / y, -1, 0.0)

    def tanh(self):
        y = math.tanh(self.v)
        return self.t.push(y, TANH, self.i, 1.0 - y * y, -1, 0.0)


def _lift(name, fallback):
    method = getattr(Var, name)

    def f(x):
        return method(x) if type(x) is Var else fallback(x)

    return f


# Math namespaces: the objectives call M.exp(x) etc.
FLOAT_MATH = SimpleNamespace(
    exp=math.exp, ln=math.log, sin=math.sin, cos=math.cos, sqrt=math.sqrt, tanh=math.tanh
)
VAR_MATH = SimpleNamespace(
    exp=_lift("exp", math.exp),
    ln=_lift("ln", math.log),
    sin=_lift("sin", math.sin),
    cos=_lift("cos", math.cos),
    sqrt=_lift("sqrt", math.sqrt),
    tanh=_lift("tanh", math.tanh),
)


def _record(f, p):
    t = Tape()
    xs = [t.leaf(x) for x in p]
    y = f(xs, VAR_MATH)
    if type(y) is not Var:  # result does not depend on the inputs
        y = t.leaf(y)
    return t, y


def _all_finite(xs):
    return all(math.isfinite(x) for x in xs)


def value_and_grad(f, p):
    """Return (f(p), grad f(p)) via one recording and one backward sweep."""
    t, y = _record(f, p)
    nodes = t.nodes
    adj = [0.0] * len(nodes)
    adj[y.i] = 1.0
    for i in range(y.i, -1, -1):
        _, a, da, b, db, _ = nodes[i]
        if a < 0:
            continue
        g = adj[i]
        adj[a] += g * da
        if b >= 0:
            adj[b] += g * db
    grad = adj[: len(p)]
    if not math.isfinite(y.v) or not _all_finite(grad):
        raise ADError("value_and_grad: non-finite result")
    return y.v, grad


def hvp(f, p, v):
    """Return the exact Hessian-vector product H(p) @ v of f."""
    if len(v) != len(p):
        raise ADError(
            "hvp: direction length %d does not match input length %d" % (len(v), len(p))
        )
    t, y = _record(f, p)
    nodes = t.nodes
    n = len(nodes)

    # Forward sweep: tangents along v (constants have tangent 0).
    tan = [0.0] * n
    tan[: len(p)] = v
    for i in range(len(p), n):
        _, a, da, b, db, _ = nodes[i]
        if a < 0:
            continue
        d = da * tan[a]
        if b >= 0:
            d += db * tan[b]
        tan[i] = d

    # Reverse sweep over dual adjoints (adj, adj_dot).
    adj = [0.0] * n
    adj_dot = [0.0] * n
    adj[y.i] = 1.0
    for i in range(y.i, -1, -1):
        op, a, da, b, db, val = nodes[i]
        if a < 0:
            continue
        # Tangents of the local partials da and db.
        dda = 0.0
        ddb = 0.0
        if op == MUL:
            dda = tan[b]
            ddb = tan[a]
        elif op == DIV:
            vb = nodes[b][5]
            dda = -tan[b] / (vb * vb)
            ddb = -tan[i] / vb + val * tan[b] / (vb * vb)
        elif op == RECIP:
            xv = nodes[a][5]
            dda = -tan[i] / xv + val * tan[a] / (xv * xv)
        elif op == EXP:
            dda = tan[i]
        elif op == LOG:
            xv = nodes[a][5]
            dda = -tan[a] / (xv * xv)
        elif op == SIN or op == COS:
            dda = -val * tan[a]
        elif op == SQRT:
            dda = -0.5 * tan[i] / (val * val)
        elif op == TANH:
            dda = -2.0 * val * tan[i]
        g = adj[i]
        gd = adj_dot[i]
        adj[a] += g * da
        adj_dot[a] += gd * da + g * dda
        if b >= 0:
            adj[b] += g * db
            adj_dot[b] += gd * db + g * ddb
    hv = adj_dot[: len(p)]
    if not _all_finite(hv):
        raise ADError("hvp: non-finite result")
    return hv


# ---------------------------------------------------------------------------
# Data generation and helpers
# ---------------------------------------------------------------------------

MASK31 = 2147483647


def lcg(state):
    return (state * 1103515245 + 12345) & MASK31


def make_vec(n, seed, scale):
    s = seed
    v = [0.0] * n
    for i in range(n):
        s = lcg(s)
        v[i] = (float(s) / float(MASK31) - 0.5) * 2.0 * scale
    return v


def to_fixed(x, n):
    """Shiki F64.to_fixed(n)."""
    return f"{x:.{n}f}"


def f64_to_string(x):
    """Shiki F64.to_string(): shortest round-trip digits, positional notation."""
    if not math.isfinite(x):
        return repr(x)
    s = format(Decimal(repr(x)), "f")
    return s[:-2] if s.endswith(".0") else s


def sigmoid(x, M):
    return 1.0 / (1.0 + M.exp(-x))


def logsumexp(xs, M):
    mx = xs[0]
    for i in range(1, len(xs)):
        if xs[i] > mx:
            mx = xs[i]
    total = 0.0
    for i in range(len(xs)):
        total += M.exp(xs[i] - mx)
    return mx + M.ln(total)


def check_grad(p, grad, f, check_dims):
    """Verify the reverse-mode gradient against central finite differences."""
    eps = 1.0e-6
    n = min(check_dims, len(p))
    max_err = 0.0
    for i in range(n):
        p_plus = list(p)
        p_plus[i] = p[i] + eps
        p_minus = list(p)
        p_minus[i] = p[i] - eps
        fd = (f(p_plus) - f(p_minus)) / (2.0 * eps)
        err = abs(grad[i] - fd)
        if err > max_err:
            max_err = err
    if max_err > 1.0e-4:
        raise ADError("gradient check failed: max_err=" + f64_to_string(max_err))
    return max_err


# ---------------------------------------------------------------------------
# 1. GMM (Gaussian Mixture Model)
#    params layout: [alphas (K), means (K*D), log_diag (K*D), lower_tri (K*tri)]
# ---------------------------------------------------------------------------


def gmm_objective(params, x_data, k, d, n, M):
    tri = d * (d - 1) // 2
    off_means = k
    off_q = off_means + k * d
    off_l = off_q + k * d

    # Precompute sum_q[c] = sum_j q[c, j]
    sum_q = [0.0] * k
    for c in range(k):
        sq = 0.0
        for j in range(d):
            sq += params[off_q + c * d + j]
        sum_q[c] = sq

    slse = 0.0
    for i in range(n):
        main_terms = [0.0] * k
        for c in range(k):
            xcentered = [0.0] * d
            for j in range(d):
                xcentered[j] = x_data[i * d + j] - params[off_means + c * d + j]
            # Q * xcentered where Q = diag(exp(q)) + lower_tri(L)
            qx = [0.0] * d
            for j in range(d):
                qx[j] = M.exp(params[off_q + c * d + j]) * xcentered[j]
            l_idx = off_l + c * tri
            for col in range(d):
                for row in range(col + 1, d):
                    qx[row] = qx[row] + params[l_idx] * xcentered[col]
                    l_idx += 1
            sqnorm = 0.0
            for j in range(d):
                sqnorm += qx[j] * qx[j]
            main_terms[c] = params[c] + sum_q[c] - 0.5 * sqnorm
        slse += logsumexp(main_terms, M)

    alphas = [0.0] * k
    for c in range(k):
        alphas[c] = params[c]
    lse_alphas = logsumexp(alphas, M)

    # Wishart prior (gamma = 1.0, m = 0)
    wishart = 0.0
    for c in range(k):
        frob = 0.0
        for j in range(d):
            eq = M.exp(params[off_q + c * d + j])
            frob += eq * eq
        for t in range(tri):
            lv = params[off_l + c * tri + t]
            frob += lv * lv
        wishart += 0.5 * frob

    return slse - float(n) * lse_alphas + wishart


# ---------------------------------------------------------------------------
# 2. Bundle Adjustment (BA)
#    params layout: [cams (M*11), points (P*3), weights (O)]
# ---------------------------------------------------------------------------


def rodrigues_rotate(rot, pt, M):
    sqtheta = rot[0] * rot[0] + rot[1] * rot[1] + rot[2] * rot[2]
    if sqtheta > 1.0e-12:
        theta = M.sqrt(sqtheta)
        costheta = M.cos(theta)
        sintheta = M.sin(theta)
        inv_theta = 1.0 / theta
        w0 = rot[0] * inv_theta
        w1 = rot[1] * inv_theta
        w2 = rot[2] * inv_theta
        # w cross pt
        c0 = w1 * pt[2] - w2 * pt[1]
        c1 = w2 * pt[0] - w0 * pt[2]
        c2 = w0 * pt[1] - w1 * pt[0]
        dot = (w0 * pt[0] + w1 * pt[1] + w2 * pt[2]) * (1.0 - costheta)
        return [
            pt[0] * costheta + c0 * sintheta + w0 * dot,
            pt[1] * costheta + c1 * sintheta + w1 * dot,
            pt[2] * costheta + c2 * sintheta + w2 * dot,
        ]
    # Small angle approximation: pt + rot x pt
    return [
        pt[0] + (rot[1] * pt[2] - rot[2] * pt[1]),
        pt[1] + (rot[2] * pt[0] - rot[0] * pt[2]),
        pt[2] + (rot[0] * pt[1] - rot[1] * pt[0]),
    ]


def ba_objective(params, obs_cam, obs_pt, obs_uv, n_cams, n_pts, M):
    off_pts = n_cams * 11
    off_w = off_pts + n_pts * 3
    n_obs = len(obs_cam)
    total = 0.0
    for i in range(n_obs):
        ci = obs_cam[i] * 11
        pi = off_pts + obs_pt[i] * 3
        w = params[off_w + i]

        rot = [params[ci], params[ci + 1], params[ci + 2]]
        translated = [
            params[pi] - params[ci + 3],
            params[pi + 1] - params[ci + 4],
            params[pi + 2] - params[ci + 5],
        ]
        x = rodrigues_rotate(rot, translated, M)
        inv_z = 1.0 / x[2]
        px = x[0] * inv_z
        py = x[1] * inv_z
        r2 = px * px + py * py
        dist = 1.0 + params[ci + 9] * r2 + params[ci + 10] * r2 * r2
        f = params[ci + 6]
        u = f * dist * px + params[ci + 7]
        v = f * dist * py + params[ci + 8]

        du = w * (u - obs_uv[i * 2])
        dv = w * (v - obs_uv[i * 2 + 1])
        reg = 1.0 - w * w
        total += du * du + dv * dv + reg * reg
    return total


# ---------------------------------------------------------------------------
# 3. LSTM (2-layer sequence model, ADBench formulation)
#    params layout per layer (8*H): weight(4*H) + bias(4*H), plus extra (3*H)
# ---------------------------------------------------------------------------


def lstm_objective(params, seq, layers, h_dim, seq_len, M):
    layer_stride = 8 * h_dim
    off_extra = layers * layer_stride
    hidden = [0.0] * (layers * h_dim)
    cell = [0.0] * (layers * h_dim)
    total_loss = 0.0

    for t in range(seq_len - 1):
        inp = [0.0] * h_dim
        for j in range(h_dim):
            inp[j] = seq[t * h_dim + j] * params[off_extra + j]

        for l in range(layers):
            base = l * layer_stride
            h_off = l * h_dim
            next_h = [0.0] * h_dim
            for j in range(h_dim):
                fg = sigmoid(inp[j] * params[base + j] + params[base + 4 * h_dim + j], M)
                ig = sigmoid(
                    hidden[h_off + j] * params[base + h_dim + j] + params[base + 5 * h_dim + j], M
                )
                og = sigmoid(
                    inp[j] * params[base + 2 * h_dim + j] + params[base + 6 * h_dim + j], M
                )
                cg = M.tanh(
                    hidden[h_off + j] * params[base + 3 * h_dim + j] + params[base + 7 * h_dim + j]
                )
                nc = cell[h_off + j] * fg + ig * cg
                nh = og * M.tanh(nc)
                cell[h_off + j] = nc
                hidden[h_off + j] = nh
                next_h[j] = nh
            inp = next_h

        # Output logits -> log-softmax negative log-likelihood against next step
        logits = [0.0] * h_dim
        for j in range(h_dim):
            logits[j] = inp[j] * params[off_extra + h_dim + j] + params[off_extra + 2 * h_dim + j]
        lse = logsumexp(logits, M)
        for j in range(h_dim):
            target = seq[(t + 1) * h_dim + j]
            total_loss += target * (lse - logits[j])
    return total_loss / float((seq_len - 1) * h_dim)


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------


def run_ad_bench(name, params, v, f, iters, run_hvp):
    """f(p, M=FLOAT_MATH) is the objective; AD calls it with Var inputs and VAR_MATH."""
    # Verify gradient accuracy once
    val, g = value_and_grad(f, params)
    max_err = check_grad(params, g, f, 8)

    # Primal timing
    t0 = time.perf_counter_ns()
    acc = 0.0
    for _ in range(iters):
        acc += f(params)
    primal_ms = (time.perf_counter_ns() - t0) / 1.0e6 / iters

    # Reverse-mode gradient timing
    t1 = time.perf_counter_ns()
    for _ in range(iters):
        _, g_i = value_and_grad(f, params)
        acc += g_i[0]
    grad_ms = (time.perf_counter_ns() - t1) / 1.0e6 / iters
    ratio = grad_ms / primal_ms if primal_ms > 0.0 else 0.0

    line = (
        name
        + " (dim="
        + str(len(params))
        + "): primal="
        + to_fixed(primal_ms, 3)
        + "ms, grad="
        + to_fixed(grad_ms, 3)
        + "ms ("
        + to_fixed(ratio, 2)
        + "x), max_fd_err="
        + f64_to_string(max_err)
        + ", f="
        + to_fixed(val, 4)
    )

    if run_hvp:
        t2 = time.perf_counter_ns()
        hv = hvp(f, params, v)
        hvp_ms = (time.perf_counter_ns() - t2) / 1.0e6
        line = line + ", hvp=" + to_fixed(hvp_ms, 3) + "ms (hv[0]=" + to_fixed(hv[0], 4) + ")"
    _ = acc
    print(line)


def main():
    print("ADBench Subset (Python Reverse AD + HVP)")

    # 1. GMM: K=5 components, D=4 dimensions, N=32 observations
    gmm_k = 5
    gmm_d = 4
    gmm_n = 32
    gmm_dim = gmm_k + gmm_k * gmm_d * 2 + gmm_k * (gmm_d * (gmm_d - 1) // 2)
    gmm_params = make_vec(gmm_dim, 101, 0.3)
    gmm_v = make_vec(gmm_dim, 102, 0.5)
    gmm_x = make_vec(gmm_n * gmm_d, 103, 1.0)
    run_ad_bench(
        "GMM (K=5, D=4, N=32)",
        gmm_params,
        gmm_v,
        lambda p, M=FLOAT_MATH: gmm_objective(p, gmm_x, gmm_k, gmm_d, gmm_n, M),
        5,
        True,
    )

    # 2. Bundle Adjustment: 4 cameras, 12 3D points, 32 observations
    n_cams = 4
    n_pts = 12
    n_obs = 32
    ba_dim = n_cams * 11 + n_pts * 3 + n_obs
    ba_params = make_vec(ba_dim, 201, 0.2)
    # Keep focal lengths positive and z-coordinates well away from zero
    for c in range(n_cams):
        ba_params[c * 11 + 5] = -5.0
        ba_params[c * 11 + 6] = 1.5
    for p_i in range(n_pts):
        ba_params[n_cams * 11 + p_i * 3 + 2] = 3.0 + float(p_i) * 0.1
    ba_v = make_vec(ba_dim, 202, 0.5)
    obs_cam = [0] * n_obs
    obs_pt = [0] * n_obs
    for i in range(n_obs):
        obs_cam[i] = i % n_cams
        obs_pt[i] = i % n_pts
    obs_uv = make_vec(n_obs * 2, 203, 0.5)
    run_ad_bench(
        "BA (cams=4, pts=12, obs=32)",
        ba_params,
        ba_v,
        lambda p, M=FLOAT_MATH: ba_objective(p, obs_cam, obs_pt, obs_uv, n_cams, n_pts, M),
        5,
        True,
    )

    # 3. LSTM: 2 layers, hidden=16, seq_len=16
    layers = 2
    h_dim = 16
    seq_len = 16
    lstm_dim = layers * 8 * h_dim + 3 * h_dim
    lstm_params = make_vec(lstm_dim, 301, 0.4)
    lstm_v = make_vec(lstm_dim, 302, 0.5)
    lstm_seq = make_vec(seq_len * h_dim, 303, 0.5)
    run_ad_bench(
        "LSTM (L=2, H=16, T=16)",
        lstm_params,
        lstm_v,
        lambda p, M=FLOAT_MATH: lstm_objective(p, lstm_seq, layers, h_dim, seq_len, M),
        5,
        False,
    )


if __name__ == "__main__":
    try:
        main()
    except ADError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
