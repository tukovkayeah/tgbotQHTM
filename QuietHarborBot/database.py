import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("orders.sqlite3")

def connect():
    return sqlite3.connect(DB)

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL,
            telegram_username TEXT,
            minecraft_nick TEXT NOT NULL,
            product_key TEXT NOT NULL,
            amount INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'awaiting_payment_setup',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")

def create_order(tg_id, tg_username, nick, product_key, amount):
    with connect() as c:
        cur = c.execute(
            "INSERT INTO orders (telegram_id, telegram_username, minecraft_nick, product_key, amount) VALUES (?, ?, ?, ?, ?)",
            (tg_id, tg_username, nick, product_key, amount)
        )
        return cur.lastrowid

def get_orders(user_id=None, limit=20):
    with connect() as c:
        if user_id is not None:
            return c.execute(
                "SELECT * FROM orders WHERE telegram_id=? ORDER BY id DESC LIMIT ?",
                (user_id, limit)
            ).fetchall()
        return c.execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

def set_status(order_id, status):
    with connect() as c:
        c.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
