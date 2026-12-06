"""Rejalashtirish mantiqi (SQLite bilan ishlaydi, framework'ga bog'liq emas)."""
import logging
import os
import sqlite3
from datetime import datetime, timedelta

log = logging.getLogger("planner")
DB_PATH = os.getenv("DB_PATH", "planner.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS materials(material_id INTEGER PRIMARY KEY, name TEXT, unit TEXT, stock_qty REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS products(product_id INTEGER PRIMARY KEY, name TEXT, unit TEXT, production_time_min INTEGER);
CREATE TABLE IF NOT EXISTS bom_items(bom_id INTEGER PRIMARY KEY, product_id INT, material_id INT, qty_per_unit REAL);
CREATE TABLE IF NOT EXISTS machines(machine_id INTEGER PRIMARY KEY, name TEXT, capacity_per_hour INT, status TEXT DEFAULT 'bosh');
CREATE TABLE IF NOT EXISTS orders(order_id INTEGER PRIMARY KEY, client_name TEXT, product_id INT, quantity INT, due_date TEXT, status TEXT DEFAULT 'yangi');
CREATE TABLE IF NOT EXISTS production_plans(plan_id INTEGER PRIMARY KEY, order_id INT, machine_id INT, start_time TEXT, end_time TEXT, status TEXT);
"""


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)
        if c.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            c.executescript("""
            INSERT INTO materials VALUES (1,'Po''lat','kg',500),(2,'Plastik','kg',300);
            INSERT INTO products VALUES (1,'Detal A','dona',30);
            INSERT INTO bom_items VALUES (1,1,1,2.5),(2,1,2,0.5);
            INSERT INTO machines VALUES (1,'Stanok-1',4,'bosh'),(2,'Stanok-2',6,'bosh');
            """)
            log.info("Boshlang'ich ma'lumotlar yuklandi")


def create_order(client_name, product_id, quantity, due_date):
    with conn() as c:
        if not c.execute("SELECT 1 FROM products WHERE product_id=?", (product_id,)).fetchone():
            raise ValueError("Bunday mahsulot yo'q")
        cur = c.execute("INSERT INTO orders(client_name,product_id,quantity,due_date) VALUES(?,?,?,?)",
                        (client_name, product_id, quantity, due_date))
        log.info("Yangi buyurtma #%s: %s x %s", cur.lastrowid, product_id, quantity)
        return cur.lastrowid


def check_stock(product_id, quantity):
    """Buyurtma uchun xomashyo yetarlimi? (yetmagan xomashyolar ro'yxatini qaytaradi)"""
    with conn() as c:
        rows = c.execute("""SELECT m.name, m.stock_qty, b.qty_per_unit*? AS need
                            FROM bom_items b JOIN materials m USING(material_id)
                            WHERE b.product_id=?""", (quantity, product_id)).fetchall()
    return [{"material": r["name"], "stock": r["stock_qty"], "need": r["need"]}
            for r in rows if r["stock_qty"] < r["need"]]


def make_plan(order_id):
    """Buyurtma uchun eng erta bo'shaydigan stanokni topib reja tuzadi."""
    with conn() as c:
        o = c.execute("SELECT o.*, p.production_time_min FROM orders o JOIN products p USING(product_id) WHERE order_id=?",
                      (order_id,)).fetchone()
        if not o:
            raise ValueError("Buyurtma topilmadi")
        short = check_stock(o["product_id"], o["quantity"])
        if short:
            log.warning("Buyurtma #%s: xomashyo yetmaydi %s", order_id, short)
            return {"ok": False, "reason": "Xomashyo yetarli emas", "missing": short}
        best = None
        for m in c.execute("SELECT * FROM machines").fetchall():
            last = c.execute("SELECT MAX(end_time) FROM production_plans WHERE machine_id=?", (m["machine_id"],)).fetchone()[0]
            free_at = datetime.fromisoformat(last) if last else datetime.now().replace(microsecond=0)
            if best is None or free_at < best[1]:
                best = (m, free_at)
        m, start = best
        minutes = o["production_time_min"] * o["quantity"] / max(m["capacity_per_hour"], 1)
        end = start + timedelta(minutes=minutes)
        c.execute("INSERT INTO production_plans(order_id,machine_id,start_time,end_time,status) VALUES(?,?,?,?,?)",
                  (order_id, m["machine_id"], start.isoformat(), end.isoformat(), "rejalashtirilgan"))
        c.execute("UPDATE orders SET status='rejalashtirilgan' WHERE order_id=?", (order_id,))
        c.execute("""UPDATE materials SET stock_qty = stock_qty - (SELECT b.qty_per_unit*? FROM bom_items b
                     WHERE b.material_id=materials.material_id AND b.product_id=?)
                     WHERE material_id IN (SELECT material_id FROM bom_items WHERE product_id=?)""",
                  (o["quantity"], o["product_id"], o["product_id"]))
        late = end.date().isoformat() > o["due_date"]
        log.info("Buyurtma #%s -> %s, %s dan %s gacha", order_id, m["name"], start, end)
        return {"ok": True, "machine": m["name"], "start": start.isoformat(),
                "end": end.isoformat(), "late": late}


def dashboard():
    with conn() as c:
        return {
            "buyurtmalar": [dict(r) for r in c.execute("SELECT status, COUNT(*) AS soni FROM orders GROUP BY status")],
            "xomashyo_qoldigi": [dict(r) for r in c.execute("SELECT name, stock_qty, unit FROM materials")],
            "stanoklar_bandligi": [dict(r) for r in c.execute(
                "SELECT m.name, COUNT(p.plan_id) AS rejalar FROM machines m LEFT JOIN production_plans p USING(machine_id) GROUP BY m.machine_id")],
        }
