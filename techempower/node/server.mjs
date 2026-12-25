#!/usr/bin/env node
// TechEmpower Web Framework Benchmarks (lightweight subset): Node.js reference
// for techempower/server.shiki.
//
//   - GET /plaintext : "Hello, World!" (text/plain; charset=utf-8)
//   - GET /json      : {"message":"Hello, World!"} (application/json)
//   - GET /db        : Single SQLite query returning a random World row as JSON
//   - GET /fortunes  : Fetch all Fortune rows, append an extra fortune, sort by
//                      message, render an HTML-escaped table
//
// Uses built-in node:http and node:sqlite (Node.js 22.5+ / 24 LTS; zero npm deps).
//
// Usage: server.mjs [--db PATH] [--port N]   (defaults: techempower.sqlite3, 8080)

import fs from "node:fs";
import http from "node:http";
import { argv, exit } from "node:process";
import { DatabaseSync } from "node:sqlite";

const HELLO_BUF = Buffer.from("Hello, World!", "utf8");
const EXTRA_FORTUNE = "Additional fortune added at request time.";
const FORTUNES_HEAD =
  "<!DOCTYPE html><html><head><title>Fortunes</title></head><body><table>" +
  "<tr><th>id</th><th>message</th></tr>";
const FORTUNES_TAIL = "</table></body></html>";

function escapeHtml(s) {
  return s
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function parseArgs() {
  let dbPath = "techempower.sqlite3";
  let port = 8080;
  const args = argv.slice(2);
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--db" && i + 1 < args.length) {
      dbPath = args[++i];
    } else if (args[i] === "--port" && i + 1 < args.length) {
      port = Number.parseInt(args[++i], 10);
    }
  }
  return { dbPath, port };
}

function main() {
  const { dbPath, port } = parseArgs();
  if (!fs.existsSync(dbPath)) {
    console.error(`database not found: ${dbPath}`);
    exit(1);
  }

  let db;
  try {
    db = new DatabaseSync(dbPath);
    db.prepare("SELECT id, randomnumber FROM world LIMIT 1").all();
    db.prepare("SELECT id, message FROM fortune LIMIT 1").all();
  } catch (e) {
    console.error(`${dbPath}: ${e.message}`);
    exit(1);
  }

  const stmtWorld = db.prepare("SELECT id, randomnumber FROM world WHERE id = ?");
  const stmtFortunes = db.prepare("SELECT id, message FROM fortune");

  const server = http.createServer((req, res) => {
    if (req.method !== "GET") {
      res.writeHead(404, { Server: "Node.js", "Content-Length": 0 });
      res.end();
      return;
    }

    const url = req.url;
    if (url === "/plaintext") {
      res.writeHead(200, {
        Server: "Node.js",
        "Content-Type": "text/plain; charset=utf-8",
        "Content-Length": HELLO_BUF.length,
      });
      res.end(HELLO_BUF);
      return;
    }

    if (url === "/json") {
      const body = Buffer.from(JSON.stringify({ message: "Hello, World!" }), "utf8");
      res.writeHead(200, {
        Server: "Node.js",
        "Content-Type": "application/json",
        "Content-Length": body.length,
      });
      res.end(body);
      return;
    }

    if (url === "/db") {
      try {
        const id = Math.floor(Math.random() * 10000) + 1;
        const row = stmtWorld.get(id);
        if (!row) {
          res.writeHead(404, { Server: "Node.js", "Content-Length": 0 });
          res.end();
          return;
        }
        const body = Buffer.from(
          JSON.stringify({ id: row.id, randomnumber: row.randomnumber }),
          "utf8"
        );
        res.writeHead(200, {
          Server: "Node.js",
          "Content-Type": "application/json",
          "Content-Length": body.length,
        });
        res.end(body);
      } catch (e) {
        console.error(`/db: ${e.message}`);
        res.writeHead(500, { Server: "Node.js", "Content-Length": 0 });
        res.end();
      }
      return;
    }

    if (url === "/fortunes") {
      try {
        const rows = stmtFortunes.all().map((r) => ({ id: r.id, message: r.message }));
        rows.push({ id: 0, message: EXTRA_FORTUNE });
        rows.sort((a, b) => (a.message < b.message ? -1 : a.message > b.message ? 1 : 0));
        let html = FORTUNES_HEAD;
        for (let i = 0; i < rows.length; i++) {
          html += `<tr><td>${rows[i].id}</td><td>${escapeHtml(rows[i].message)}</td></tr>`;
        }
        html += FORTUNES_TAIL;
        const body = Buffer.from(html, "utf8");
        res.writeHead(200, {
          Server: "Node.js",
          "Content-Type": "text/html; charset=utf-8",
          "Content-Length": body.length,
        });
        res.end(body);
      } catch (e) {
        console.error(`/fortunes: ${e.message}`);
        res.writeHead(500, { Server: "Node.js", "Content-Length": 0 });
        res.end();
      }
      return;
    }

    res.writeHead(404, { Server: "Node.js", "Content-Length": 0 });
    res.end();
  });

  server.keepAliveTimeout = 60000;
  server.listen(port, "127.0.0.1", () => {
    console.log(`Node.js TechEmpower server listening on http://127.0.0.1:${port}`);
  });
}

main();
