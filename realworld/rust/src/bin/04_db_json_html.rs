use serde::Serialize;
use std::ffi::{CStr, CString};
use std::os::raw::{c_char, c_int, c_void};
use std::ptr;
use std::time::Instant;

const MASK: i64 = 0x7FFF_FFFF;
const SQLITE_OK: c_int = 0;
const SQLITE_ROW: c_int = 100;
const SQLITE_OPEN_READONLY: c_int = 0x0000_0001;

#[link(name = "sqlite3")]
extern "C" {
    fn sqlite3_open_v2(
        filename: *const c_char,
        pp_db: *mut *mut c_void,
        flags: c_int,
        z_vfs: *const c_char,
    ) -> c_int;
    fn sqlite3_close(db: *mut c_void) -> c_int;
    fn sqlite3_prepare_v2(
        db: *mut c_void,
        z_sql: *const c_char,
        n_byte: c_int,
        pp_stmt: *mut *mut c_void,
        pz_tail: *mut *const c_char,
    ) -> c_int;
    fn sqlite3_bind_int64(stmt: *mut c_void, idx: c_int, val: i64) -> c_int;
    fn sqlite3_step(stmt: *mut c_void) -> c_int;
    fn sqlite3_reset(stmt: *mut c_void) -> c_int;
    fn sqlite3_finalize(stmt: *mut c_void) -> c_int;
    fn sqlite3_column_int64(stmt: *mut c_void, i_col: c_int) -> i64;
    fn sqlite3_column_text(stmt: *mut c_void, i_col: c_int) -> *const c_char;
}

struct UserRow {
    id: i64,
    name: String,
    tier: i64,
}

struct OrderRow {
    _id: i64,
    _user_id: i64,
    title: String,
    price: i64,
    qty: i64,
}

#[derive(Serialize)]
struct ApiResponse {
    user_id: i64,
    user_name: String,
    order_count: usize,
    total_yen: i64,
    html_snippet: String,
}

fn html_escape_into(s: &str, out: &mut String) {
    for ch in s.chars() {
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&#39;"),
            _ => out.push(ch),
        }
    }
}

fn render_html(u: &UserRow, orders: &[OrderRow], total: i64) -> String {
    let mut buf = String::with_capacity(512);
    buf.push_str("<section data-tier=\"");
    buf.push_str(&u.tier.to_string());
    buf.push_str("\"><h2>");
    html_escape_into(&u.name, &mut buf);
    buf.push_str("</h2><ul>");
    for o in orders {
        buf.push_str("<li>");
        html_escape_into(&o.title, &mut buf);
        buf.push_str(" x");
        buf.push_str(&o.qty.to_string());
        buf.push_str("</li>");
    }
    buf.push_str("</ul><p>");
    buf.push_str(&total.to_string());
    buf.push_str("</p></section>");
    buf
}

unsafe fn col_str(stmt: *mut c_void, col: c_int) -> String {
    let p = sqlite3_column_text(stmt, col);
    if p.is_null() {
        String::new()
    } else {
        CStr::from_ptr(p).to_string_lossy().into_owned()
    }
}

unsafe fn handle_request(
    stmt_user: *mut c_void,
    stmt_orders: *mut c_void,
    uid: i64,
) -> Result<i64, &'static str> {
    sqlite3_reset(stmt_user);
    sqlite3_bind_int64(stmt_user, 1, uid);
    if sqlite3_step(stmt_user) != SQLITE_ROW {
        return Err("missing user");
    }
    let u = UserRow {
        id: sqlite3_column_int64(stmt_user, 0),
        name: col_str(stmt_user, 1),
        tier: sqlite3_column_int64(stmt_user, 2),
    };

    sqlite3_reset(stmt_orders);
    sqlite3_bind_int64(stmt_orders, 1, uid);
    let mut orders = Vec::new();
    while sqlite3_step(stmt_orders) == SQLITE_ROW {
        orders.push(OrderRow {
            _id: sqlite3_column_int64(stmt_orders, 0),
            _user_id: sqlite3_column_int64(stmt_orders, 1),
            title: col_str(stmt_orders, 2),
            price: sqlite3_column_int64(stmt_orders, 3),
            qty: sqlite3_column_int64(stmt_orders, 4),
        });
    }
    let mut total: i64 = 0;
    for o in &orders {
        total += o.price * o.qty;
    }

    let snippet = render_html(&u, &orders, total);
    let resp = ApiResponse {
        user_id: u.id,
        user_name: u.name,
        order_count: orders.len(),
        total_yen: total,
        html_snippet: snippet.clone(),
    };
    let payload = serde_json::to_string(&resp).map_err(|_| "json error")?;
    Ok((total + (payload.len() as i64) * 17 + (snippet.len() as i64) * 3) & MASK)
}

fn main() {
    unsafe {
        let path = CString::new("realworld.sqlite3").unwrap();
        let mut db: *mut c_void = ptr::null_mut();
        assert_eq!(
            sqlite3_open_v2(path.as_ptr(), &mut db, SQLITE_OPEN_READONLY, ptr::null()),
            SQLITE_OK
        );

        let q_user = CString::new("SELECT id, name, tier FROM users WHERE id = ?1").unwrap();
        let mut stmt_user: *mut c_void = ptr::null_mut();
        assert_eq!(
            sqlite3_prepare_v2(db, q_user.as_ptr(), -1, &mut stmt_user, ptr::null_mut()),
            SQLITE_OK
        );

        let q_orders = CString::new(
            "SELECT id, user_id, title, price, qty FROM orders WHERE user_id = ?1 ORDER BY id",
        )
        .unwrap();
        let mut stmt_orders: *mut c_void = ptr::null_mut();
        assert_eq!(
            sqlite3_prepare_v2(db, q_orders.as_ptr(), -1, &mut stmt_orders, ptr::null_mut()),
            SQLITE_OK
        );

        // Warmup
        for i in 0..20i64 {
            let _ = handle_request(stmt_user, stmt_orders, (i % 500) + 1).unwrap();
        }

        let n_req: usize = 1000;
        let mut lats = Vec::with_capacity(n_req);
        let mut acc: i64 = 0;
        let t0 = Instant::now();
        for i in 0..n_req as i64 {
            let uid = ((i * 37) % 500) + 1;
            let r0 = Instant::now();
            let v = handle_request(stmt_user, stmt_orders, uid).unwrap();
            let r1 = r0.elapsed().as_nanos();
            acc = (acc + v) & MASK;
            lats.push(r1);
        }
        let total_ms = t0.elapsed().as_nanos() as f64 / 1_000_000.0;
        lats.sort_unstable();
        let p50 = lats[(n_req * 50) / 100] as f64 / 1000.0;
        let p99 = lats[(n_req * 99) / 100] as f64 / 1000.0;
        println!(
            "RESULT 4A_db_json_html checksum={} median_ms={:.6} p50_us={:.3} p99_us={:.3}",
            acc, total_ms, p50, p99
        );

        sqlite3_finalize(stmt_user);
        sqlite3_finalize(stmt_orders);
        sqlite3_close(db);
    }
}
