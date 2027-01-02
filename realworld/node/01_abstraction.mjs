import { performance } from "node:perf_hooks";

const MASK = 0x7fffffff;

class StandardTax {
  constructor(rateBps) {
    this.rateBps = rateBps;
  }
  compute(subtotal) {
    return Math.trunc((subtotal * this.rateBps) / 10000);
  }
}

class ReducedTax {
  constructor(rateBps, cap) {
    this.rateBps = rateBps;
    this.cap = cap;
  }
  compute(subtotal) {
    const t = Math.trunc((subtotal * this.rateBps) / 10000);
    return t > this.cap ? this.cap : t;
  }
}

class ExemptTax {
  constructor(fee) {
    this.fee = fee;
  }
  compute(subtotal) {
    return subtotal > 0 ? this.fee : 0;
  }
}

function makeOrders(n) {
  const out = new Array(n);
  let s = 246353424n;
  const mask = 0x7fffffffn;
  for (let i = 0; i < n; i++) {
    s = (s * 1103515245n + 12345n) & mask;
    const price = Number(s % 20000n) - 500;
    s = (s * 1103515245n + 12345n) & mask;
    const qty = Number(s % 12n) - 1;
    s = (s * 1103515245n + 12345n) & mask;
    const discount_bps = Number(s % 2500n);
    const category = i % 3;
    out[i] = { id: i, price, qty, discount_bps, category };
  }
  return out;
}

function calcTaxConcrete(cat, subtotal) {
  if (cat === 0) {
    return Math.trunc((subtotal * 1000) / 10000);
  } else if (cat === 1) {
    const t = Math.trunc((subtotal * 800) / 10000);
    return t > 5000 ? 5000 : t;
  } else {
    return subtotal > 0 ? 150 : 0;
  }
}

function runLoopConcrete(orders) {
  let acc = 0;
  for (let i = 0; i < orders.length; i++) {
    const o = orders[i];
    if (o.price > 0 && o.qty > 0) {
      const raw = o.price * o.qty;
      const discounted = raw - Math.trunc((raw * o.discount_bps) / 10000);
      const total = discounted + calcTaxConcrete(o.category, discounted);
      acc = (acc + total + o.id) & MASK;
    }
  }
  return acc;
}

function checkPositive(v, msg) {
  return v > 0 ? { ok: true, value: v } : { ok: false, error: msg };
}

function validateAndPrice(o) {
  const rp = checkPositive(o.price, "bad price");
  if (!rp.ok) return rp;
  const rq = checkPositive(o.qty, "bad qty");
  if (!rq.ok) return rq;
  const raw = rp.value * rq.value;
  const discounted = raw - Math.trunc((raw * o.discount_bps) / 10000);
  return {
    ok: true,
    value: discounted + calcTaxConcrete(o.category, discounted) + o.id,
  };
}

function runIterResult(orders) {
  return orders
    .values()
    .filter((o) => o.price > 0 && o.qty > 0)
    .map((o) => {
      const r = validateAndPrice(o);
      return r.ok ? r.value : 0;
    })
    .reduce((acc, v) => (acc + v) & MASK, 0);
}

function runDynTrait(orders, rules) {
  let acc = 0;
  for (let i = 0; i < orders.length; i++) {
    const o = orders[i];
    if (o.price > 0 && o.qty > 0) {
      const raw = o.price * o.qty;
      const discounted = raw - Math.trunc((raw * o.discount_bps) / 10000);
      const tax = rules[o.category].compute(discounted);
      acc = (acc + discounted + tax + o.id) & MASK;
    }
  }
  return acc;
}

function medianMs(samples) {
  samples.sort((a, b) => a - b);
  return samples[Math.floor(samples.length / 2)];
}

const orders = makeOrders(400000);
const rules = [
  new StandardTax(1000),
  new ReducedTax(800, 5000),
  new ExemptTax(150),
];

// Warmup
runLoopConcrete(orders);
runIterResult(orders);
runDynTrait(orders, rules);

const t1a = [];
let c1a = 0;
for (let i = 0; i < 5; i++) {
  const s0 = performance.now();
  c1a = runLoopConcrete(orders);
  t1a.push(performance.now() - s0);
}

const t1b = [];
let c1b = 0;
for (let i = 0; i < 5; i++) {
  const s0 = performance.now();
  c1b = runIterResult(orders);
  t1b.push(performance.now() - s0);
}

const t1c = [];
let c1c = 0;
for (let i = 0; i < 5; i++) {
  const s0 = performance.now();
  c1c = runDynTrait(orders, rules);
  t1c.push(performance.now() - s0);
}

console.log(`RESULT 1A_loop_concrete checksum=${c1a} median_ms=${medianMs(t1a).toFixed(6)}`);
console.log(`RESULT 1B_iter_result checksum=${c1b} median_ms=${medianMs(t1b).toFixed(6)}`);
console.log(`RESULT 1C_dyn_trait checksum=${c1c} median_ms=${medianMs(t1c).toFixed(6)}`);
