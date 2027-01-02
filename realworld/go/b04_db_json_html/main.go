package main

/*
#cgo LDFLAGS: -lsqlite3
#include <sqlite3.h>
#include <stdlib.h>

static const char* col_text_c(sqlite3_stmt* stmt, int col) {
    const unsigned char* p = sqlite3_column_text(stmt, col);
    return p ? (const char*)p : "";
}
*/
import "C"

import (
	"bytes"
	"encoding/json"
	"fmt"
	"slices"
	"strconv"
	"strings"
	"time"
	"unsafe"
)

const mask int64 = 0x7FFFFFFF

type UserRow struct {
	id   int64
	name string
	tier int64
}

type OrderRow struct {
	id     int64
	userID int64
	title  string
	price  int64
	qty    int64
}

type ApiResponse struct {
	UserID      int64  `json:"user_id"`
	UserName    string `json:"user_name"`
	OrderCount  int    `json:"order_count"`
	TotalYen    int64  `json:"total_yen"`
	HTMLSnippet string `json:"html_snippet"`
}

func htmlEscapeInto(s string, sb *strings.Builder) {
	for i := 0; i < len(s); i++ {
		switch s[i] {
		case '&':
			sb.WriteString("&amp;")
		case '<':
			sb.WriteString("&lt;")
		case '>':
			sb.WriteString("&gt;")
		case '"':
			sb.WriteString("&quot;")
		case '\'':
			sb.WriteString("&#39;")
		default:
			sb.WriteByte(s[i])
		}
	}
}

func renderHTML(u UserRow, orders []OrderRow, total int64) string {
	var sb strings.Builder
	sb.Grow(512)
	sb.WriteString(`<section data-tier="`)
	sb.WriteString(strconv.FormatInt(u.tier, 10))
	sb.WriteString(`"><h2>`)
	htmlEscapeInto(u.name, &sb)
	sb.WriteString(`</h2><ul>`)
	for _, o := range orders {
		sb.WriteString(`<li>`)
		htmlEscapeInto(o.title, &sb)
		sb.WriteString(` x`)
		sb.WriteString(strconv.FormatInt(o.qty, 10))
		sb.WriteString(`</li>`)
	}
	sb.WriteString(`</ul><p>`)
	sb.WriteString(strconv.FormatInt(total, 10))
	sb.WriteString(`</p></section>`)
	return sb.String()
}

func handleRequest(stmtUser, stmtOrders *C.sqlite3_stmt, uid int64) (int64, error) {
	C.sqlite3_reset(stmtUser)
	C.sqlite3_bind_int64(stmtUser, 1, C.sqlite3_int64(uid))
	if C.sqlite3_step(stmtUser) != C.SQLITE_ROW {
		return 0, fmt.Errorf("missing user")
	}
	u := UserRow{
		id:   int64(C.sqlite3_column_int64(stmtUser, 0)),
		name: C.GoString(C.col_text_c(stmtUser, 1)),
		tier: int64(C.sqlite3_column_int64(stmtUser, 2)),
	}

	C.sqlite3_reset(stmtOrders)
	C.sqlite3_bind_int64(stmtOrders, 1, C.sqlite3_int64(uid))
	var orders []OrderRow
	var total int64
	for C.sqlite3_step(stmtOrders) == C.SQLITE_ROW {
		price := int64(C.sqlite3_column_int64(stmtOrders, 3))
		qty := int64(C.sqlite3_column_int64(stmtOrders, 4))
		total += price * qty
		orders = append(orders, OrderRow{
			id:     int64(C.sqlite3_column_int64(stmtOrders, 0)),
			userID: int64(C.sqlite3_column_int64(stmtOrders, 1)),
			title:  C.GoString(C.col_text_c(stmtOrders, 2)),
			price:  price,
			qty:    qty,
		})
	}

	snippet := renderHTML(u, orders, total)
	resp := ApiResponse{
		UserID:      u.id,
		UserName:    u.name,
		OrderCount:  len(orders),
		TotalYen:    total,
		HTMLSnippet: snippet,
	}
	var jbuf bytes.Buffer
	enc := json.NewEncoder(&jbuf)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(resp); err != nil {
		return 0, err
	}
	payloadLen := int64(jbuf.Len() - 1) // strip trailing newline added by Encoder.Encode
	return (total + payloadLen*17 + int64(len(snippet))*3) & mask, nil
}

func main() {
	cPath := C.CString("realworld.sqlite3")
	defer C.free(unsafe.Pointer(cPath))
	var db *C.sqlite3
	if rc := C.sqlite3_open_v2(cPath, &db, C.SQLITE_OPEN_READONLY, nil); rc != C.SQLITE_OK {
		panic("sqlite3_open_v2 failed")
	}
	defer C.sqlite3_close(db)

	cQUser := C.CString("SELECT id, name, tier FROM users WHERE id = ?1")
	defer C.free(unsafe.Pointer(cQUser))
	var stmtUser *C.sqlite3_stmt
	if rc := C.sqlite3_prepare_v2(db, cQUser, -1, &stmtUser, nil); rc != C.SQLITE_OK {
		panic("prepare user failed")
	}
	defer C.sqlite3_finalize(stmtUser)

	cQOrders := C.CString("SELECT id, user_id, title, price, qty FROM orders WHERE user_id = ?1 ORDER BY id")
	defer C.free(unsafe.Pointer(cQOrders))
	var stmtOrders *C.sqlite3_stmt
	if rc := C.sqlite3_prepare_v2(db, cQOrders, -1, &stmtOrders, nil); rc != C.SQLITE_OK {
		panic("prepare orders failed")
	}
	defer C.sqlite3_finalize(stmtOrders)

	for i := int64(0); i < 20; i++ {
		if _, err := handleRequest(stmtUser, stmtOrders, (i%500)+1); err != nil {
			panic(err)
		}
	}

	const nReq = 1000
	lats := make([]int64, 0, nReq)
	var acc int64
	t0 := time.Now()
	for i := int64(0); i < nReq; i++ {
		uid := ((i * 37) % 500) + 1
		r0 := time.Now()
		v, err := handleRequest(stmtUser, stmtOrders, uid)
		if err != nil {
			panic(err)
		}
		lats = append(lats, time.Since(r0).Nanoseconds())
		acc = (acc + v) & mask
	}
	totalMs := float64(time.Since(t0).Nanoseconds()) / 1e6
	slices.Sort(lats)
	p50 := float64(lats[(nReq*50)/100]) / 1000.0
	p99 := float64(lats[(nReq*99)/100]) / 1000.0
	fmt.Printf("RESULT 4A_db_json_html checksum=%d median_ms=%.6f p50_us=%.3f p99_us=%.3f\n", acc, totalMs, p50, p99)
}
