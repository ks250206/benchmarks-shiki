use std::collections::HashMap;
use std::hint::black_box;
use std::sync::Arc;
use std::thread;
use std::time::Instant;

const MASK: i64 = 0x7FFF_FFFF;

struct ConfigEntry {
    key: String,
    weight: i64,
    tag: String,
}

enum RespTree {
    Leaf(i64, String),
    Branch(i64, Box<RespTree>, Box<RespTree>),
}

fn make_shared_config() -> Arc<Vec<ConfigEntry>> {
    let mut cfg = Vec::with_capacity(512);
    for i in 0..512i64 {
        cfg.push(ConfigEntry {
            key: format!("cfg_item_{}", i),
            weight: (i * 17 + 13) % 1000,
            tag: format!("tier_{}", i % 7),
        });
    }
    Arc::new(cfg)
}

fn build_tree(seed: i64, depth: i32) -> RespTree {
    if depth == 0 {
        RespTree::Leaf(seed & 1023, format!("v{}", seed & 63))
    } else {
        let l = build_tree((seed * 31 + 7) & MASK, depth - 1);
        let r = build_tree((seed * 37 + 11) & MASK, depth - 1);
        RespTree::Branch(seed & 255, Box::new(l), Box::new(r))
    }
}

fn sum_tree(t: &RespTree) -> i64 {
    match t {
        RespTree::Leaf(v, s) => (*v + s.len() as i64) & MASK,
        RespTree::Branch(v, l, r) => (*v + sum_tree(l) + sum_tree(r)) & MASK,
    }
}

fn process_job(cfg: &[ConfigEntry], job_id: i64) -> i64 {
    let mut acc: i64 = 0;
    let mut buf = String::with_capacity(128);
    for k in 0..24i64 {
        let idx = ((job_id * 13 + k * 7) & 511) as usize;
        let e = &cfg[idx];
        acc = (acc + e.weight * (k + 1) + e.key.len() as i64 + e.tag.len() as i64) & MASK;
        if k < 4 {
            buf.push_str(&e.tag);
        }
    }
    let tr = build_tree(job_id + 1, 6);
    (acc + sum_tree(&tr) + buf.len() as i64) & MASK
}

fn run_worker(cfg: &[ConfigEntry], worker_id: i64, num_workers: i64, total_jobs: i64) -> i64 {
    let mut acc: i64 = 0;
    let mut j = worker_id;
    while j < total_jobs {
        acc = (acc + process_job(cfg, j)) & MASK;
        j += num_workers;
    }
    acc
}

fn run_single(cfg: &[ConfigEntry], total_jobs: i64) -> i64 {
    let mut acc: i64 = 0;
    for j in 0..total_jobs {
        acc = (acc + process_job(cfg, j)) & MASK;
    }
    acc
}

fn median_ms(mut samples: Vec<u128>) -> f64 {
    samples.sort_unstable();
    samples[samples.len() / 2] as f64 / 1_000_000.0
}

fn main() {
    let cfg = make_shared_config();
    let total_jobs: i64 = 8000;

    // Warmup
    black_box(run_single(&cfg, 400));

    let mut t_single = Vec::with_capacity(3);
    let mut c_single = 0;
    for _ in 0..3 {
        let s0 = Instant::now();
        c_single = run_single(&cfg, total_jobs);
        t_single.push(s0.elapsed().as_nanos());
    }

    let mut t_par = Vec::with_capacity(3);
    let mut c_par = 0;
    for _ in 0..3 {
        let s0 = Instant::now();
        let sum = thread::scope(|s| {
            let mut handles = Vec::with_capacity(4);
            for w in 0..4i64 {
                let c = Arc::clone(&cfg);
                handles.push(s.spawn(move || run_worker(&c, w, 4, total_jobs)));
            }
            let mut total = 0i64;
            for h in handles {
                total = (total + h.join().unwrap()) & MASK;
            }
            total
        });
        c_par = sum;
        t_par.push(s0.elapsed().as_nanos());
    }

    let n_req: usize = 500;
    let mut lats = Vec::with_capacity(n_req);
    let mut c_lat: i64 = 0;
    for i in 0..n_req as i64 {
        let s0 = Instant::now();
        let tr = build_tree(i * 19 + 3, 8);
        let mut m: HashMap<String, i64> = HashMap::new();
        for k in 0..32i64 {
            let e = &cfg[((i + k * 5) & 511) as usize];
            m.insert(e.key.clone(), e.weight + k);
        }
        let lookup = *m.get(&cfg[(i & 511) as usize].key).unwrap_or(&0);
        let v = (sum_tree(&tr) + m.len() as i64 + lookup) & MASK;
        c_lat = (c_lat + v) & MASK;
        drop(tr);
        drop(m);
        lats.push(s0.elapsed().as_nanos());
    }
    lats.sort_unstable();
    let p50 = lats[(n_req * 50) / 100] as f64 / 1000.0;
    let p95 = lats[(n_req * 95) / 100] as f64 / 1000.0;
    let p99 = lats[(n_req * 99) / 100] as f64 / 1000.0;
    let pmax = lats[n_req - 1] as f64 / 1000.0;

    println!("RESULT 3A_single_thread checksum={} median_ms={:.6}", c_single, median_ms(t_single));
    println!("RESULT 3A_parallel_4t checksum={} median_ms={:.6}", c_par, median_ms(t_par));
    println!(
        "RESULT 3B_p99_drop_us checksum={} median_ms={:.3} p95_us={:.3} p99_us={:.3} max_us={:.3}",
        c_lat, p50, p95, p99, pmax
    );
}
