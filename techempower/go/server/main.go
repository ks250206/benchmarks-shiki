// TechEmpower Web Framework Benchmarks (lightweight subset) in Go: the Go
// reference for techempower/server.shiki.
//
//   - GET /plaintext : "Hello, World!" (text/plain)
//   - GET /json      : {"message":"Hello, World!"} (application/json)
//   - GET /db        : Single SQLite query returning a random World row as JSON
//   - GET /fortunes  : Fetch all Fortune rows, append an extra fortune, sort by
//     message, render an HTML-escaped table
//
// net/http, database/sql and the pure-Go SQLite driver modernc.org/sqlite (no
// cgo). Every response carries "Server: Go"; anything else is a 404.
//
// Usage: server [--db PATH] [--port N]   (defaults: techempower.sqlite3, 8080)
package main

import (
	"database/sql"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"log"
	"math/rand"
	"net"
	"net/http"
	"os"
	"runtime"
	"sort"
	"strconv"
	"strings"

	_ "modernc.org/sqlite"
)

type message struct {
	Message string `json:"message"`
}

type world struct {
	ID           int64 `json:"id"`
	RandomNumber int64 `json:"randomnumber"`
}

type fortune struct {
	ID      int64
	Message string
}

// htmlEscaper escapes the same characters as Shiki's std.html.escape.
var htmlEscaper = strings.NewReplacer("&", "&amp;", "<", "&lt;", ">", "&gt;", `"`, "&quot;", "'", "&#39;")

type server struct {
	worldStmt   *sql.Stmt
	fortuneStmt *sql.Stmt
}

func writeBody(w http.ResponseWriter, contentType string, body []byte) {
	h := w.Header()
	h.Set("Content-Type", contentType)
	h.Set("Content-Length", strconv.Itoa(len(body)))
	w.WriteHeader(http.StatusOK)
	w.Write(body)
}

func (s *server) handlePlaintext(w http.ResponseWriter) error {
	writeBody(w, "text/plain; charset=utf-8", []byte("Hello, World!"))
	return nil
}

func (s *server) handleJSON(w http.ResponseWriter) error {
	body, err := json.Marshal(message{Message: "Hello, World!"})
	if err != nil {
		return err
	}
	writeBody(w, "application/json", body)
	return nil
}

func (s *server) handleDB(w http.ResponseWriter) error {
	var row world
	err := s.worldStmt.QueryRow(rand.Intn(10000)+1).Scan(&row.ID, &row.RandomNumber)
	if errors.Is(err, sql.ErrNoRows) {
		w.WriteHeader(http.StatusNotFound)
		return nil
	}
	if err != nil {
		return err
	}
	body, err := json.Marshal(row)
	if err != nil {
		return err
	}
	writeBody(w, "application/json", body)
	return nil
}

func (s *server) handleFortunes(w http.ResponseWriter) error {
	rows, err := s.fortuneStmt.Query()
	if err != nil {
		return err
	}
	defer rows.Close()
	var list []fortune
	for rows.Next() {
		var f fortune
		if err := rows.Scan(&f.ID, &f.Message); err != nil {
			return err
		}
		list = append(list, f)
	}
	if err := rows.Err(); err != nil {
		return err
	}
	list = append(list, fortune{ID: 0, Message: "Additional fortune added at request time."})
	sort.SliceStable(list, func(i, j int) bool { return list[i].Message < list[j].Message })

	var b strings.Builder
	b.WriteString("<!DOCTYPE html><html><head><title>Fortunes</title></head><body><table><tr><th>id</th><th>message</th></tr>")
	for _, f := range list {
		b.WriteString("<tr><td>")
		b.WriteString(strconv.FormatInt(f.ID, 10))
		b.WriteString("</td><td>")
		htmlEscaper.WriteString(&b, f.Message)
		b.WriteString("</td></tr>")
	}
	b.WriteString("</table></body></html>")
	writeBody(w, "text/html; charset=utf-8", []byte(b.String()))
	return nil
}

func (s *server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Server", "Go")
	var err error
	switch {
	case r.Method == http.MethodGet && r.URL.Path == "/plaintext":
		err = s.handlePlaintext(w)
	case r.Method == http.MethodGet && r.URL.Path == "/json":
		err = s.handleJSON(w)
	case r.Method == http.MethodGet && r.URL.Path == "/db":
		err = s.handleDB(w)
	case r.Method == http.MethodGet && r.URL.Path == "/fortunes":
		err = s.handleFortunes(w)
	default:
		w.WriteHeader(http.StatusNotFound)
	}
	if err != nil {
		log.Print(err)
		w.WriteHeader(http.StatusInternalServerError)
	}
}

func run() error {
	dbPath := flag.String("db", "techempower.sqlite3", "SQLite database seeded by seed.py")
	port := flag.Int("port", 8080, "TCP port on 127.0.0.1")
	flag.Parse()

	// sql.Open would create a missing file; fail early instead.
	if _, err := os.Stat(*dbPath); err != nil {
		return err
	}
	db, err := sql.Open("sqlite", *dbPath)
	if err != nil {
		return err
	}
	defer db.Close()
	conns := 4 * runtime.GOMAXPROCS(0)
	db.SetMaxOpenConns(conns)
	db.SetMaxIdleConns(conns)

	worldStmt, err := db.Prepare("SELECT id, randomnumber FROM world WHERE id = ?")
	if err != nil {
		return err
	}
	fortuneStmt, err := db.Prepare("SELECT id, message FROM fortune")
	if err != nil {
		return err
	}
	// Preparing does not check the schema; run both queries once.
	if err := worldStmt.QueryRow(1).Scan(new(int64), new(int64)); err != nil && !errors.Is(err, sql.ErrNoRows) {
		return err
	}
	rows, err := fortuneStmt.Query()
	if err != nil {
		return err
	}
	rows.Close()

	addr := "127.0.0.1:" + strconv.Itoa(*port)
	ln, err := net.Listen("tcp", addr)
	if err != nil {
		return err
	}
	fmt.Println("Go TechEmpower server listening on http://" + addr)
	return http.Serve(ln, &server{worldStmt: worldStmt, fortuneStmt: fortuneStmt})
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
