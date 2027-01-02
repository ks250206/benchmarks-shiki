#!/usr/bin/env python3
"""Create deterministic realworld.sqlite3 with Japanese UTF-8 & HTML-escaping test data."""
import sqlite3, sys
from pathlib import Path

db_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "realworld.sqlite3"
if db_path.exists():
    db_path.unlink()

conn = sqlite3.connect(str(db_path))
cur = conn.cursor()
cur.executescript("""
CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  tier INTEGER NOT NULL
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL,
  title TEXT NOT NULL,
  price INTEGER NOT NULL,
  qty INTEGER NOT NULL
);
CREATE INDEX idx_orders_user ON orders(user_id);
""")

surnames = ["佐藤", "鈴木", "高橋", "田中", "伊藤", "渡辺", "山本", "中村", "小林", "加藤"]
givens = ["太郎", "花子", "健太", "美咲", "翔太", "陽菜", "大輔", "結衣", "蓮", "さくら"]
titles = [
    "高性能ノートPC <Pro 14>",
    "機械式キーボード & マウスセット",
    "4K モニター \"UltraWide\" モデル",
    "USB-C ハブ (7-in-1) '軽量版'",
    "ノイズキャンセリングヘッドホン",
    "日本語技術書「コンパイラ設計」",
    "外付けSSD 2TB <高速転送>",
    "エルゴノミクスチェア & クッション",
]

s = 123456789
def nxt():
    global s
    s = (s * 1103515245 + 12345) & 0x7FFFFFFF
    return s

users = []
for uid in range(1, 501):
    name = f"{surnames[uid % len(surnames)]} {givens[(uid // 10) % len(givens)]} #{uid}"
    tier = uid % 3
    users.append((uid, name, tier))
cur.executemany("INSERT INTO users(id, name, tier) VALUES (?, ?, ?)", users)

orders = []
oid = 1
for uid in range(1, 501):
    cnt = 3 + (nxt() % 5)  # 3..7 orders per user
    for _ in range(cnt):
        t = titles[nxt() % len(titles)]
        price = 500 + (nxt() % 50000)
        qty = 1 + (nxt() % 5)
        orders.append((oid, uid, t, price, qty))
        oid += 1
cur.executemany("INSERT INTO orders(id, user_id, title, price, qty) VALUES (?, ?, ?, ?, ?)", orders)
conn.commit()
conn.close()
print(f"Seeded {db_path}: {len(users)} users, {len(orders)} orders")
