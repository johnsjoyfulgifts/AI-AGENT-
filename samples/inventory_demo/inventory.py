"""Sample inventory module (agent smoke-test project). SQLite-backed, parameterised queries."""
import sqlite3

class Inventory:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS items(sku TEXT PRIMARY KEY, name TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>=0), price REAL NOT NULL CHECK(price>=0))")

    def add(self, sku, name, qty, price):
        if not sku or not name: raise ValueError("sku and name required")
        self.db.execute("INSERT INTO items VALUES(?,?,?,?)", (sku, name, qty, price)); self.db.commit()

    def adjust(self, sku, delta):
        cur = self.db.execute("UPDATE items SET qty=qty+? WHERE sku=? AND qty+?>=0", (delta, sku, delta))
        if cur.rowcount == 0: raise ValueError("unknown sku or insufficient stock")
        self.db.commit()

    def get(self, sku):
        return self.db.execute("SELECT sku,name,qty,price FROM items WHERE sku=?", (sku,)).fetchone()

    def low_stock(self, threshold=5):
        return self.db.execute("SELECT sku,name,qty FROM items WHERE qty<=? ORDER BY qty,sku", (threshold,)).fetchall()

    def total_value(self):
        return round(self.db.execute("SELECT COALESCE(SUM(qty*price),0) FROM items").fetchone()[0], 2)
