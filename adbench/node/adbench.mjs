#!/usr/bin/env node
// Node.js reference implementation of adbench/adbench.shiki.
//
// ADBench subset (https://github.com/microsoft/ADBench):
//   1. GMM  (Gaussian Mixture Model negative log-likelihood + Wishart prior)
//   2. BA   (Bundle Adjustment: Rodrigues rotation + radial distortion + Zach robustifier)
//   3. LSTM (2-layer Long Short-Term Memory sequence negative log-likelihood)
//
// Tape-based reverse-mode AD + forward-over-reverse exact Hessian-vector product.
// Standard library only (zero npm dependencies).

import { hrtime } from "node:process";

// ---------------------------------------------------------------------------
// Tape-based reverse-mode AD
// ---------------------------------------------------------------------------

const LEAF = 0;
const LINEAR = 1;
const MUL = 2;
const DIV = 3;
const RECIP = 4;
const EXP = 5;
const LOG = 6;
const SIN = 7;
const COS = 8;
const SQRT = 9;
const TANH = 10;

class Tape {
  constructor() {
    this.op = [];
    this.a = [];
    this.da = [];
    this.b = [];
    this.db = [];
    this.val = [];
  }

  push(val, op, a, da, b, db) {
    const idx = this.op.length;
    this.op.push(op);
    this.a.push(a);
    this.da.push(da);
    this.b.push(b);
    this.db.push(db);
    this.val.push(val);
    return { t: this, i: idx, v: val };
  }

  leaf(val) {
    return this.push(val, LEAF, -1, 0.0, -1, 0.0);
  }
}

const FLOAT_M = {
  add: (a, b) => a + b,
  sub: (a, b) => a - b,
  mul: (a, b) => a * b,
  div: (a, b) => a / b,
  neg: (a) => -a,
  gt: (a, b) => a > b,
  exp: Math.exp,
  ln: Math.log,
  sin: Math.sin,
  cos: Math.cos,
  sqrt: Math.sqrt,
  tanh: Math.tanh,
};

const VAR_M = {
  add(a, b) {
    const av = typeof a === "object";
    const bv = typeof b === "object";
    if (av && bv) return a.t.push(a.v + b.v, LINEAR, a.i, 1.0, b.i, 1.0);
    if (av) return a.t.push(a.v + b, LINEAR, a.i, 1.0, -1, 0.0);
    if (bv) return b.t.push(a + b.v, LINEAR, b.i, 1.0, -1, 0.0);
    return a + b;
  },
  sub(a, b) {
    const av = typeof a === "object";
    const bv = typeof b === "object";
    if (av && bv) return a.t.push(a.v - b.v, LINEAR, a.i, 1.0, b.i, -1.0);
    if (av) return a.t.push(a.v - b, LINEAR, a.i, 1.0, -1, 0.0);
    if (bv) return b.t.push(a - b.v, LINEAR, b.i, -1.0, -1, 0.0);
    return a - b;
  },
  mul(a, b) {
    const av = typeof a === "object";
    const bv = typeof b === "object";
    if (av && bv) return a.t.push(a.v * b.v, MUL, a.i, b.v, b.i, a.v);
    if (av) return a.t.push(a.v * b, LINEAR, a.i, b, -1, 0.0);
    if (bv) return b.t.push(a * b.v, LINEAR, b.i, a, -1, 0.0);
    return a * b;
  },
  div(a, b) {
    const av = typeof a === "object";
    const bv = typeof b === "object";
    if (av && bv) {
      const q = a.v / b.v;
      return a.t.push(q, DIV, a.i, 1.0 / b.v, b.i, -q / b.v);
    }
    if (av) return a.t.push(a.v / b, LINEAR, a.i, 1.0 / b, -1, 0.0);
    if (bv) {
      const y = a / b.v;
      return b.t.push(y, RECIP, b.i, -y / b.v, -1, 0.0);
    }
    return a / b;
  },
  neg(a) {
    if (typeof a === "object") return a.t.push(-a.v, LINEAR, a.i, -1.0, -1, 0.0);
    return -a;
  },
  gt(a, b) {
    const av = typeof a === "object" ? a.v : a;
    const bv = typeof b === "object" ? b.v : b;
    return av > bv;
  },
  exp(x) {
    if (typeof x === "object") {
      const y = Math.exp(x.v);
      return x.t.push(y, EXP, x.i, y, -1, 0.0);
    }
    return Math.exp(x);
  },
  ln(x) {
    if (typeof x === "object") {
      return x.t.push(Math.log(x.v), LOG, x.i, 1.0 / x.v, -1, 0.0);
    }
    return Math.log(x);
  },
  sin(x) {
    if (typeof x === "object") {
      return x.t.push(Math.sin(x.v), SIN, x.i, Math.cos(x.v), -1, 0.0);
    }
    return Math.sin(x);
  },
  cos(x) {
    if (typeof x === "object") {
      return x.t.push(Math.cos(x.v), COS, x.i, -Math.sin(x.v), -1, 0.0);
    }
    return Math.cos(x);
  },
  sqrt(x) {
    if (typeof x === "object") {
      const y = Math.sqrt(x.v);
      return x.t.push(y, SQRT, x.i, 0.5 / y, -1, 0.0);
    }
    return Math.sqrt(x);
  },
  tanh(x) {
    if (typeof x === "object") {
      const y = Math.tanh(x.v);
      return x.t.push(y, TANH, x.i, 1.0 - y * y, -1, 0.0);
    }
    return Math.tanh(x);
  },
};

function record(f, p) {
  const t = new Tape();
  const xs = new Array(p.length);
  for (let i = 0; i < p.length; i++) xs[i] = t.leaf(p[i]);
  let y = f(xs, VAR_M);
  if (typeof y !== "object") y = t.leaf(y);
  return { t, y };
}

function allFinite(xs) {
  for (let i = 0; i < xs.length; i++) {
    if (!Number.isFinite(xs[i])) return false;
  }
  return true;
}

function valueAndGrad(f, p) {
  const { t, y } = record(f, p);
  const n = t.op.length;
  const aArr = t.a;
  const daArr = t.da;
  const bArr = t.b;
  const dbArr = t.db;
  const adj = new Float64Array(n);
  adj[y.i] = 1.0;
  for (let i = y.i; i >= 0; i--) {
    const a = aArr[i];
    if (a < 0) continue;
    const g = adj[i];
    adj[a] += g * daArr[i];
    const b = bArr[i];
    if (b >= 0) adj[b] += g * dbArr[i];
  }
  const grad = new Array(p.length);
  for (let i = 0; i < p.length; i++) grad[i] = adj[i];
  if (!Number.isFinite(y.v) || !allFinite(grad)) {
    throw new Error("value_and_grad: non-finite result");
  }
  return { val: y.v, grad };
}

function hvp(f, p, v) {
  if (v.length !== p.length) {
    throw new Error(`hvp: direction length ${v.length} does not match input length ${p.length}`);
  }
  const { t, y } = record(f, p);
  const n = t.op.length;
  const opArr = t.op;
  const aArr = t.a;
  const daArr = t.da;
  const bArr = t.b;
  const dbArr = t.db;
  const valArr = t.val;

  const tan = new Float64Array(n);
  for (let i = 0; i < p.length; i++) tan[i] = v[i];
  for (let i = p.length; i < n; i++) {
    const a = aArr[i];
    if (a < 0) continue;
    let d = daArr[i] * tan[a];
    const b = bArr[i];
    if (b >= 0) d += dbArr[i] * tan[b];
    tan[i] = d;
  }

  const adj = new Float64Array(n);
  const adjDot = new Float64Array(n);
  adj[y.i] = 1.0;
  for (let i = y.i; i >= 0; i--) {
    const a = aArr[i];
    if (a < 0) continue;
    const op = opArr[i];
    const b = bArr[i];
    const da = daArr[i];
    const db = dbArr[i];
    const val = valArr[i];
    let dda = 0.0;
    let ddb = 0.0;
    if (op === MUL) {
      dda = tan[b];
      ddb = tan[a];
    } else if (op === DIV) {
      const vb = valArr[b];
      dda = -tan[b] / (vb * vb);
      ddb = -tan[i] / vb + (val * tan[b]) / (vb * vb);
    } else if (op === RECIP) {
      const xv = valArr[a];
      dda = -tan[i] / xv + (val * tan[a]) / (xv * xv);
    } else if (op === EXP) {
      dda = tan[i];
    } else if (op === LOG) {
      const xv = valArr[a];
      dda = -tan[a] / (xv * xv);
    } else if (op === SIN || op === COS) {
      dda = -val * tan[a];
    } else if (op === SQRT) {
      dda = (-0.5 * tan[i]) / (val * val);
    } else if (op === TANH) {
      dda = -2.0 * val * tan[i];
    }
    const g = adj[i];
    const gd = adjDot[i];
    adj[a] += g * da;
    adjDot[a] += gd * da + g * dda;
    if (b >= 0) {
      adj[b] += g * db;
      adjDot[b] += gd * db + g * ddb;
    }
  }
  const hv = new Array(p.length);
  for (let i = 0; i < p.length; i++) hv[i] = adjDot[i];
  if (!allFinite(hv)) {
    throw new Error("hvp: non-finite result");
  }
  return hv;
}

// ---------------------------------------------------------------------------
// Data generation and helpers
// ---------------------------------------------------------------------------

const MASK31 = 2147483647;

function lcg(state) {
  return (Math.imul(state, 1103515245) + 12345) & MASK31;
}

function makeVec(n, seed, scale) {
  let s = seed;
  const v = new Array(n);
  for (let i = 0; i < n; i++) {
    s = lcg(s);
    v[i] = (s / MASK31 - 0.5) * 2.0 * scale;
  }
  return v;
}

function sigmoid(x, M) {
  return M.div(1.0, M.add(1.0, M.exp(M.neg(x))));
}

function logsumexp(xs, M) {
  let mx = xs[0];
  for (let i = 1; i < xs.length; i++) {
    if (M.gt(xs[i], mx)) mx = xs[i];
  }
  let total = 0.0;
  for (let i = 0; i < xs.length; i++) {
    total = M.add(total, M.exp(M.sub(xs[i], mx)));
  }
  return M.add(mx, M.ln(total));
}

function checkGrad(p, grad, f, checkDims) {
  const eps = 1.0e-6;
  const n = Math.min(checkDims, p.length);
  let maxErr = 0.0;
  for (let i = 0; i < n; i++) {
    const pPlus = p.slice();
    pPlus[i] = p[i] + eps;
    const pMinus = p.slice();
    pMinus[i] = p[i] - eps;
    const fd = (f(pPlus, FLOAT_M) - f(pMinus, FLOAT_M)) / (2.0 * eps);
    const err = Math.abs(grad[i] - fd);
    if (err > maxErr) maxErr = err;
  }
  if (maxErr > 1.0e-4) {
    throw new Error("gradient check failed: max_err=" + String(maxErr));
  }
  return maxErr;
}

// ---------------------------------------------------------------------------
// 1. GMM
// ---------------------------------------------------------------------------

function gmmObjective(params, xData, k, d, n, M) {
  const tri = (d * (d - 1)) >> 1;
  const offMeans = k;
  const offQ = offMeans + k * d;
  const offL = offQ + k * d;

  const sumQ = new Array(k);
  for (let c = 0; c < k; c++) {
    let sq = 0.0;
    for (let j = 0; j < d; j++) {
      sq = M.add(sq, params[offQ + c * d + j]);
    }
    sumQ[c] = sq;
  }

  let slse = 0.0;
  const mainTerms = new Array(k);
  const xcentered = new Array(d);
  const qx = new Array(d);
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < k; c++) {
      for (let j = 0; j < d; j++) {
        xcentered[j] = M.sub(xData[i * d + j], params[offMeans + c * d + j]);
      }
      for (let j = 0; j < d; j++) {
        qx[j] = M.mul(M.exp(params[offQ + c * d + j]), xcentered[j]);
      }
      let lIdx = offL + c * tri;
      for (let col = 0; col < d; col++) {
        for (let row = col + 1; row < d; row++) {
          qx[row] = M.add(qx[row], M.mul(params[lIdx], xcentered[col]));
          lIdx++;
        }
      }
      let sqnorm = 0.0;
      for (let j = 0; j < d; j++) {
        sqnorm = M.add(sqnorm, M.mul(qx[j], qx[j]));
      }
      mainTerms[c] = M.sub(M.add(params[c], sumQ[c]), M.mul(0.5, sqnorm));
    }
    slse = M.add(slse, logsumexp(mainTerms, M));
  }

  const alphas = new Array(k);
  for (let c = 0; c < k; c++) alphas[c] = params[c];
  const lseAlphas = logsumexp(alphas, M);

  let wishart = 0.0;
  for (let c = 0; c < k; c++) {
    let frob = 0.0;
    for (let j = 0; j < d; j++) {
      const eq = M.exp(params[offQ + c * d + j]);
      frob = M.add(frob, M.mul(eq, eq));
    }
    for (let t = 0; t < tri; t++) {
      const lv = params[offL + c * tri + t];
      frob = M.add(frob, M.mul(lv, lv));
    }
    wishart = M.add(wishart, M.mul(0.5, frob));
  }

  return M.add(M.sub(slse, M.mul(n, lseAlphas)), wishart);
}

// ---------------------------------------------------------------------------
// 2. Bundle Adjustment
// ---------------------------------------------------------------------------

function rodriguesRotate(rot, pt, M) {
  const sqtheta = M.add(
    M.add(M.mul(rot[0], rot[0]), M.mul(rot[1], rot[1])),
    M.mul(rot[2], rot[2])
  );
  if (M.gt(sqtheta, 1.0e-12)) {
    const theta = M.sqrt(sqtheta);
    const costheta = M.cos(theta);
    const sintheta = M.sin(theta);
    const invTheta = M.div(1.0, theta);
    const w0 = M.mul(rot[0], invTheta);
    const w1 = M.mul(rot[1], invTheta);
    const w2 = M.mul(rot[2], invTheta);
    const c0 = M.sub(M.mul(w1, pt[2]), M.mul(w2, pt[1]));
    const c1 = M.sub(M.mul(w2, pt[0]), M.mul(w0, pt[2]));
    const c2 = M.sub(M.mul(w0, pt[1]), M.mul(w1, pt[0]));
    const dot = M.mul(
      M.add(M.add(M.mul(w0, pt[0]), M.mul(w1, pt[1])), M.mul(w2, pt[2])),
      M.sub(1.0, costheta)
    );
    return [
      M.add(M.add(M.mul(pt[0], costheta), M.mul(c0, sintheta)), M.mul(w0, dot)),
      M.add(M.add(M.mul(pt[1], costheta), M.mul(c1, sintheta)), M.mul(w1, dot)),
      M.add(M.add(M.mul(pt[2], costheta), M.mul(c2, sintheta)), M.mul(w2, dot)),
    ];
  }
  return [
    M.add(pt[0], M.sub(M.mul(rot[1], pt[2]), M.mul(rot[2], pt[1]))),
    M.add(pt[1], M.sub(M.mul(rot[2], pt[0]), M.mul(rot[0], pt[2]))),
    M.add(pt[2], M.sub(M.mul(rot[0], pt[1]), M.mul(rot[1], pt[0]))),
  ];
}

function baObjective(params, obsCam, obsPt, obsUv, nCams, nPts, M) {
  const offPts = nCams * 11;
  const offW = offPts + nPts * 3;
  const nObs = obsCam.length;
  let total = 0.0;
  for (let i = 0; i < nObs; i++) {
    const ci = obsCam[i] * 11;
    const pi = offPts + obsPt[i] * 3;
    const w = params[offW + i];

    const rot = [params[ci], params[ci + 1], params[ci + 2]];
    const translated = [
      M.sub(params[pi], params[ci + 3]),
      M.sub(params[pi + 1], params[ci + 4]),
      M.sub(params[pi + 2], params[ci + 5]),
    ];
    const x = rodriguesRotate(rot, translated, M);
    const invZ = M.div(1.0, x[2]);
    const px = M.mul(x[0], invZ);
    const py = M.mul(x[1], invZ);
    const r2 = M.add(M.mul(px, px), M.mul(py, py));
    const dist = M.add(
      M.add(1.0, M.mul(params[ci + 9], r2)),
      M.mul(M.mul(params[ci + 10], r2), r2)
    );
    const f = params[ci + 6];
    const u = M.add(M.mul(M.mul(f, dist), px), params[ci + 7]);
    const v = M.add(M.mul(M.mul(f, dist), py), params[ci + 8]);

    const du = M.mul(w, M.sub(u, obsUv[i * 2]));
    const dv = M.mul(w, M.sub(v, obsUv[i * 2 + 1]));
    const reg = M.sub(1.0, M.mul(w, w));
    total = M.add(total, M.add(M.add(M.mul(du, du), M.mul(dv, dv)), M.mul(reg, reg)));
  }
  return total;
}

// ---------------------------------------------------------------------------
// 3. LSTM
// ---------------------------------------------------------------------------

function lstmObjective(params, seq, layers, hDim, seqLen, M) {
  const layerStride = 8 * hDim;
  const offExtra = layers * layerStride;
  const hidden = new Array(layers * hDim).fill(0.0);
  const cell = new Array(layers * hDim).fill(0.0);
  let totalLoss = 0.0;

  for (let t = 0; t < seqLen - 1; t++) {
    let inp = new Array(hDim);
    for (let j = 0; j < hDim; j++) {
      inp[j] = M.mul(seq[t * hDim + j], params[offExtra + j]);
    }

    for (let l = 0; l < layers; l++) {
      const base = l * layerStride;
      const hOff = l * hDim;
      const nextH = new Array(hDim);
      for (let j = 0; j < hDim; j++) {
        const fg = sigmoid(
          M.add(M.mul(inp[j], params[base + j]), params[base + 4 * hDim + j]),
          M
        );
        const ig = sigmoid(
          M.add(M.mul(hidden[hOff + j], params[base + hDim + j]), params[base + 5 * hDim + j]),
          M
        );
        const og = sigmoid(
          M.add(M.mul(inp[j], params[base + 2 * hDim + j]), params[base + 6 * hDim + j]),
          M
        );
        const cg = M.tanh(
          M.add(M.mul(hidden[hOff + j], params[base + 3 * hDim + j]), params[base + 7 * hDim + j])
        );
        const nc = M.add(M.mul(cell[hOff + j], fg), M.mul(ig, cg));
        const nh = M.mul(og, M.tanh(nc));
        cell[hOff + j] = nc;
        hidden[hOff + j] = nh;
        nextH[j] = nh;
      }
      inp = nextH;
    }

    const logits = new Array(hDim);
    for (let j = 0; j < hDim; j++) {
      logits[j] = M.add(
        M.mul(inp[j], params[offExtra + hDim + j]),
        params[offExtra + 2 * hDim + j]
      );
    }
    const lse = logsumexp(logits, M);
    for (let j = 0; j < hDim; j++) {
      const target = seq[(t + 1) * hDim + j];
      totalLoss = M.add(totalLoss, M.mul(target, M.sub(lse, logits[j])));
    }
  }
  return M.div(totalLoss, (seqLen - 1) * hDim);
}

// ---------------------------------------------------------------------------
// Driver
// ---------------------------------------------------------------------------

function runAdBench(name, params, v, f, iters, runHvp) {
  const { val, grad } = valueAndGrad(f, params);
  const maxErr = checkGrad(params, grad, f, 8);

  const t0 = hrtime.bigint();
  let acc = 0.0;
  for (let i = 0; i < iters; i++) {
    acc += f(params, FLOAT_M);
  }
  const primalMs = Number(hrtime.bigint() - t0) / 1.0e6 / iters;

  const t1 = hrtime.bigint();
  for (let i = 0; i < iters; i++) {
    const { grad: gi } = valueAndGrad(f, params);
    acc += gi[0];
  }
  const gradMs = Number(hrtime.bigint() - t1) / 1.0e6 / iters;
  const ratio = primalMs > 0.0 ? gradMs / primalMs : 0.0;

  let line =
    `${name} (dim=${params.length}): primal=${primalMs.toFixed(3)}ms, ` +
    `grad=${gradMs.toFixed(3)}ms (${ratio.toFixed(2)}x), ` +
    `max_fd_err=${String(maxErr)}, f=${val.toFixed(4)}`;

  if (runHvp) {
    const t2 = hrtime.bigint();
    const hv = hvp(f, params, v);
    const hvpMs = Number(hrtime.bigint() - t2) / 1.0e6;
    line += `, hvp=${hvpMs.toFixed(3)}ms (hv[0]=${hv[0].toFixed(4)})`;
  }
  if (acc === Number.POSITIVE_INFINITY) console.error("");
  console.log(line);
}

function main() {
  console.log("ADBench Subset (Node.js Reverse AD + HVP)");

  const gmmK = 5;
  const gmmD = 4;
  const gmmN = 32;
  const gmmDim = gmmK + gmmK * gmmD * 2 + gmmK * ((gmmD * (gmmD - 1)) >> 1);
  const gmmParams = makeVec(gmmDim, 101, 0.3);
  const gmmV = makeVec(gmmDim, 102, 0.5);
  const gmmX = makeVec(gmmN * gmmD, 103, 1.0);
  runAdBench(
    "GMM (K=5, D=4, N=32)",
    gmmParams,
    gmmV,
    (p, M) => gmmObjective(p, gmmX, gmmK, gmmD, gmmN, M),
    5,
    true
  );

  const nCams = 4;
  const nPts = 12;
  const nObs = 32;
  const baDim = nCams * 11 + nPts * 3 + nObs;
  const baParams = makeVec(baDim, 201, 0.2);
  for (let c = 0; c < nCams; c++) {
    baParams[c * 11 + 5] = -5.0;
    baParams[c * 11 + 6] = 1.5;
  }
  for (let pI = 0; pI < nPts; pI++) {
    baParams[nCams * 11 + pI * 3 + 2] = 3.0 + pI * 0.1;
  }
  const baV = makeVec(baDim, 202, 0.5);
  const obsCam = new Int32Array(nObs);
  const obsPt = new Int32Array(nObs);
  for (let i = 0; i < nObs; i++) {
    obsCam[i] = i % nCams;
    obsPt[i] = i % nPts;
  }
  const obsUv = makeVec(nObs * 2, 203, 0.5);
  runAdBench(
    "BA (cams=4, pts=12, obs=32)",
    baParams,
    baV,
    (p, M) => baObjective(p, obsCam, obsPt, obsUv, nCams, nPts, M),
    5,
    true
  );

  const layers = 2;
  const hDim = 16;
  const seqLen = 16;
  const lstmDim = layers * 8 * hDim + 3 * hDim;
  const lstmParams = makeVec(lstmDim, 301, 0.4);
  const lstmV = makeVec(lstmDim, 302, 0.5);
  const lstmSeq = makeVec(seqLen * hDim, 303, 0.5);
  runAdBench(
    "LSTM (L=2, H=16, T=16)",
    lstmParams,
    lstmV,
    (p, M) => lstmObjective(p, lstmSeq, layers, hDim, seqLen, M),
    5,
    false
  );
}

main();
