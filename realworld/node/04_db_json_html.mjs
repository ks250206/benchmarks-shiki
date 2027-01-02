import { performance } from "node:perf_hooks";
import { DatabaseSync } from "node:sqlite";

const MASK = 0x7fffffff;

const ESC_MAP = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

function htmlEscape(s) {
  return s.replace(/[&<>"']/g, (ch) => ESC_MAP[ch]);
}

function renderHtml(u, orders, total) {
  let buf = `<section data-tier="${u.tier}"><h2>${htmlEscape(u.name)}</h2><ul>`;
  for (let i = 0; i < orders.length; i++) {
    const o = orders[i];
    buf += `<li>${htmlEscape(o.title)} x${o.qty}</li>`;
  }
  buf += `</ul><p>${total}</p></section>`;
  return buf;
}

const db = new DatabaseSync("realworld.sqlite3", { readOnly: true });
const stmtUser = db.prepare("SELECT id, name, tier FROM users WHERE id = ?");
const stmtOrders = db.prepare(
  "SELECT id, user_id, title, price, qty FROM orders WHERE user_id = ? ORDER BY id"
);

function handleRequest(uid) {
  const u = stmtUser.get(uid);
  if (!u) throw new Error("missing user");
  const orders = stmtOrders.all(uid);
  let total = 0;
  for (let i = 0; i < orders.length; i++) {
    total += orders[i].price * orders[i].qty;
  }
  const snippet = renderHtml(u, orders, total);
  const payload = JSON.stringify({
    user_id: u.id,
    user_name: u.name,
    order_count: orders.length,
    total_yen: total,
    html_snippet: snippet,
  });
  return (
    (total +
      Buffer.byteLength(payload, "utf8") * 17 +
      Buffer.byteLength(snippet, "utf8") * 3) &
    MASK
  );
}

// Warmup
for (let i = 0; i < 20; i++) {
  handleRequest((i % 500) + 1);
}

const nReq = 1000;
const lats = new Array(nReq);
let acc = 0;
const t0 = performance.now();
for (let i = 0; i < nReq; i++) {
  const uid = ((i * 37) % 500) + 1;
  const r0 = performance.now();
  const v = handleRequest(uid);
  lats[i] = (performance.now() - r0) * 1000.0; // us
  acc = (acc + v) & MASK;
}
const totalMs = performance.now() - t0;
lats.sort((a, b) => a - b);
const p50 = lats[Math.floor((nReq * 50) / 100)];
const p99 = lats[Math.floor((nReq * 99) / 100)];

console.log(
  `RESULT 4A_db_json_html checksum=${acc} median_ms=${totalMs.toFixed(6)} p50_us=${p50.toFixed(3)} p99_us=${p99.toFixed(3)}`
);
db.close();
