from fastmcp import FastMCP
import sqlite3
import json
import os
from datetime import datetime

mcp = FastMCP("Zaiqa Restaurant MCP Server")

DB_PATH = os.path.join(os.path.dirname(__file__), "orders.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE,
            customer_name TEXT,
            phone TEXT,
            address TEXT,
            items TEXT,
            total INTEGER,
            payment_method TEXT,
            status TEXT DEFAULT 'pending',
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

@mcp.tool()
def save_order(
    customer_name: str,
    phone: str,
    address: str,
    items: str,
    total: int,
    payment_method: str
) -> str:
    """Save a confirmed customer order to the database."""
    order_id = "ZQ-" + datetime.now().strftime("%Y%m%d%H%M%S")
    timestamp = datetime.now().isoformat()
    conn = get_db()
    conn.execute("""
        INSERT INTO orders (order_id, customer_name, phone, address, items, total, payment_method, status, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
    """, (order_id, customer_name, phone, address, items, total, payment_method, timestamp))
    conn.commit()
    conn.close()
    return f"Order saved successfully. Order ID: {order_id}"

@mcp.tool()
def get_order(order_id: str) -> str:
    """Get a specific order by order ID."""
    conn = get_db()
    row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    conn.close()
    if row:
        return json.dumps(dict(row))
    return "Order not found."

@mcp.tool()
def update_status(order_id: str, status: str) -> str:
    """Update the status of an order. Status options: pending, preparing, out_for_delivery, delivered."""
    conn = get_db()
    conn.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
    conn.commit()
    conn.close()
    return f"Order {order_id} status updated to {status}."

@mcp.tool()
def get_all_orders(status: str = None) -> str:
    """Get all orders, optionally filtered by status."""
    conn = get_db()
    if status:
        rows = conn.execute("SELECT * FROM orders WHERE status = ? ORDER BY timestamp DESC", (status,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM orders ORDER BY timestamp DESC").fetchall()
    conn.close()
    return json.dumps([dict(r) for r in rows])

@mcp.tool()
def get_menu(category: str = None) -> str:
    """Get the restaurant menu. Optionally filter by category: burgers, pizza, sides, deals, drinks, desserts."""
    from menu import MENU
    if category and category in MENU:
        return json.dumps({category: MENU[category]})
    return json.dumps(MENU)

if __name__ == "__main__":
    mcp.run(transport="stdio")
