use std::hint::black_box;
use std::time::Instant;

const MASK: i64 = 0x7FFF_FFFF;

#[derive(Clone, Copy)]
struct Order {
    id: i64,
    price: i64,
    qty: i64,
    discount_bps: i64,
    category: i64,
}

trait TaxRule {
    fn compute(&self, subtotal: i64) -> i64;
}

struct StandardTax {
    rate_bps: i64,
}
struct ReducedTax {
    rate_bps: i64,
    cap: i64,
}
struct ExemptTax {
    fee: i64,
}

impl TaxRule for StandardTax {
    fn compute(&self, subtotal: i64) -> i64 {
        (subtotal * self.rate_bps) / 10000
    }
}

impl TaxRule for ReducedTax {
    fn compute(&self, subtotal: i64) -> i64 {
        let t = (subtotal * self.rate_bps) / 10000;
        if t > self.cap { self.cap } else { t }
    }
}

impl TaxRule for ExemptTax {
    fn compute(&self, subtotal: i64) -> i64 {
        if subtotal > 0 { self.fee } else { 0 }
    }
}

fn make_orders(n: usize) -> Vec<Order> {
    let mut out = Vec::with_capacity(n);
    let mut s: i64 = 246353424;
    for i in 0..n as i64 {
        s = (s * 1103515245 + 12345) & MASK;
        let price = (s % 20000) - 500;
        s = (s * 1103515245 + 12345) & MASK;
        let qty = (s % 12) - 1;
        s = (s * 1103515245 + 12345) & MASK;
        let disc = s % 2500;
        let cat = i % 3;
        out.push(Order {
            id: i,
            price,
            qty,
            discount_bps: disc,
            category: cat,
        });
    }
    out
}

#[inline]
fn calc_tax_concrete(cat: i64, subtotal: i64) -> i64 {
    if cat == 0 {
        (subtotal * 1000) / 10000
    } else if cat == 1 {
        let t = (subtotal * 800) / 10000;
        if t > 5000 { 5000 } else { t }
    } else if subtotal > 0 {
        150
    } else {
        0
    }
}

#[inline(never)]
fn run_loop_concrete(orders: &[Order]) -> i64 {
    let mut acc: i64 = 0;
    for o in orders {
        if o.price > 0 && o.qty > 0 {
            let raw = o.price * o.qty;
            let discounted = raw - (raw * o.discount_bps) / 10000;
            let total = discounted + calc_tax_concrete(o.category, discounted);
            acc = (acc + total + o.id) & MASK;
        }
    }
    acc
}

fn check_positive(v: i64, msg: &'static str) -> Result<i64, &'static str> {
    if v > 0 { Ok(v) } else { Err(msg) }
}

fn validate_and_price(o: Order) -> Result<i64, &'static str> {
    let p = check_positive(o.price, "bad price")?;
    let q = check_positive(o.qty, "bad qty")?;
    let raw = p * q;
    let discounted = raw - (raw * o.discount_bps) / 10000;
    Ok(discounted + calc_tax_concrete(o.category, discounted) + o.id)
}

#[inline(never)]
fn run_iter_result(orders: &[Order]) -> i64 {
    orders
        .iter()
        .copied()
        .filter(|o| o.price > 0 && o.qty > 0)
        .map(|o| validate_and_price(o).unwrap_or(0))
        .fold(0i64, |acc, v| (acc + v) & MASK)
}

#[inline(never)]
fn run_dyn_trait(orders: &[Order], rules: &[Box<dyn TaxRule>]) -> i64 {
    let mut acc: i64 = 0;
    for o in orders {
        if o.price > 0 && o.qty > 0 {
            let raw = o.price * o.qty;
            let discounted = raw - (raw * o.discount_bps) / 10000;
            let tax = rules[o.category as usize].compute(discounted);
            acc = (acc + discounted + tax + o.id) & MASK;
        }
    }
    acc
}

fn median_ms(mut samples: Vec<u128>) -> f64 {
    samples.sort_unstable();
    samples[samples.len() / 2] as f64 / 1_000_000.0
}

fn main() {
    let orders = make_orders(400_000);
    let rules: Vec<Box<dyn TaxRule>> = vec![
        Box::new(StandardTax { rate_bps: 1000 }),
        Box::new(ReducedTax { rate_bps: 800, cap: 5000 }),
        Box::new(ExemptTax { fee: 150 }),
    ];

    // Warmup
    black_box(run_loop_concrete(&orders));
    black_box(run_iter_result(&orders));
    black_box(run_dyn_trait(&orders, &rules));

    let mut t1a = Vec::with_capacity(5);
    let mut c1a = 0;
    for _ in 0..5 {
        let s0 = Instant::now();
        c1a = run_loop_concrete(black_box(&orders));
        t1a.push(s0.elapsed().as_nanos());
    }

    let mut t1b = Vec::with_capacity(5);
    let mut c1b = 0;
    for _ in 0..5 {
        let s0 = Instant::now();
        c1b = run_iter_result(black_box(&orders));
        t1b.push(s0.elapsed().as_nanos());
    }

    let mut t1c = Vec::with_capacity(5);
    let mut c1c = 0;
    for _ in 0..5 {
        let s0 = Instant::now();
        c1c = run_dyn_trait(black_box(&orders), black_box(&rules));
        t1c.push(s0.elapsed().as_nanos());
    }

    println!("RESULT 1A_loop_concrete checksum={} median_ms={:.6}", c1a, median_ms(t1a));
    println!("RESULT 1B_iter_result checksum={} median_ms={:.6}", c1b, median_ms(t1b));
    println!("RESULT 1C_dyn_trait checksum={} median_ms={:.6}", c1c, median_ms(t1c));
}
