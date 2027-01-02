import { performance } from "node:perf_hooks";
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";

const MASK = 0x7fffffff;

function makeSharedConfig() {
  const cfg = new Array(512);
  for (let i = 0; i < 512; i++) {
    cfg[i] = {
      key: `cfg_item_${i}`,
      weight: (i * 17 + 13) % 1000,
      tag: `tier_${i % 7}`,
    };
  }
  return cfg;
}

function buildTree(seed, depth) {
  if (depth === 0) {
    return { leaf: true, val: seed & 1023, str: `v${seed & 63}` };
  }
  const l = buildTree((seed * 31 + 7) & MASK, depth - 1);
  const r = buildTree((seed * 37 + 11) & MASK, depth - 1);
  return { leaf: false, val: seed & 255, l, r };
}

function sumTree(t) {
  if (t.leaf) {
    return (t.val + t.str.length) & MASK;
  }
  return (t.val + sumTree(t.l) + sumTree(t.r)) & MASK;
}

function processJob(cfg, jobId) {
  let acc = 0;
  let buf = "";
  for (let k = 0; k < 24; k++) {
    const idx = (jobId * 13 + k * 7) & 511;
    const e = cfg[idx];
    acc = (acc + e.weight * (k + 1) + e.key.length + e.tag.length) & MASK;
    if (k < 4) {
      buf += e.tag;
    }
  }
  const tr = buildTree(jobId + 1, 6);
  return (acc + sumTree(tr) + buf.length) & MASK;
}

function runWorker(cfg, workerId, numWorkers, totalJobs) {
  let acc = 0;
  for (let j = workerId; j < totalJobs; j += numWorkers) {
    acc = (acc + processJob(cfg, j)) & MASK;
  }
  return acc;
}

function runSingle(cfg, totalJobs) {
  let acc = 0;
  for (let j = 0; j < totalJobs; j++) {
    acc = (acc + processJob(cfg, j)) & MASK;
  }
  return acc;
}

function medianMs(samples) {
  samples.sort((a, b) => a - b);
  return samples[Math.floor(samples.length / 2)];
}

if (!isMainThread) {
  const { cfg, workerId, numWorkers } = workerData;
  parentPort.on("message", ({ totalJobs }) => {
    const res = runWorker(cfg, workerId, numWorkers, totalJobs);
    parentPort.postMessage(res);
  });
} else {
  const cfg = makeSharedConfig();
  const totalJobs = 8000;

  // Warmup single
  runSingle(cfg, 400);

  const tSingle = [];
  let cSingle = 0;
  for (let i = 0; i < 3; i++) {
    const s0 = performance.now();
    cSingle = runSingle(cfg, totalJobs);
    tSingle.push(performance.now() - s0);
  }

  // Create persistent 4-worker pool (mirrors Shiki/Go thread pool)
  const workers = [];
  for (let w = 0; w < 4; w++) {
    workers.push(
      new Worker(new URL(import.meta.url), {
        workerData: { cfg, workerId: w, numWorkers: 4 },
      })
    );
  }

  async function runParallel(jobs) {
    const promises = workers.map(
      (wk) =>
        new Promise((resolve, reject) => {
          wk.once("message", resolve);
          wk.once("error", reject);
          wk.postMessage({ totalJobs: jobs });
        })
    );
    const parts = await Promise.all(promises);
    let sum = 0;
    for (let i = 0; i < parts.length; i++) sum = (sum + parts[i]) & MASK;
    return sum;
  }

  // Warmup worker pool
  await runParallel(400);

  const tPar = [];
  let cPar = 0;
  for (let i = 0; i < 3; i++) {
    const s0 = performance.now();
    cPar = await runParallel(totalJobs);
    tPar.push(performance.now() - s0);
  }

  for (const wk of workers) await wk.terminate();

  const nReq = 500;
  const lats = new Array(nReq);
  let cLat = 0;
  for (let i = 0; i < nReq; i++) {
    const s0 = performance.now();
    const tr = buildTree(i * 19 + 3, 8);
    const m = new Map();
    for (let k = 0; k < 32; k++) {
      const e = cfg[(i + k * 5) & 511];
      m.set(e.key, e.weight + k);
    }
    const v = (sumTree(tr) + m.size + (m.get(cfg[i & 511].key) ?? 0)) & MASK;
    cLat = (cLat + v) & MASK;
    lats[i] = (performance.now() - s0) * 1000.0; // us
  }
  lats.sort((a, b) => a - b);
  const p50 = lats[Math.floor((nReq * 50) / 100)];
  const p95 = lats[Math.floor((nReq * 95) / 100)];
  const p99 = lats[Math.floor((nReq * 99) / 100)];
  const pmax = lats[nReq - 1];

  console.log(`RESULT 3A_single_thread checksum=${cSingle} median_ms=${medianMs(tSingle).toFixed(6)}`);
  console.log(`RESULT 3A_parallel_4t checksum=${cPar} median_ms=${medianMs(tPar).toFixed(6)}`);
  console.log(
    `RESULT 3B_p99_drop_us checksum=${cLat} median_ms=${p50.toFixed(3)} p95_us=${p95.toFixed(3)} p99_us=${p99.toFixed(3)} max_us=${pmax.toFixed(3)}`
  );
}
