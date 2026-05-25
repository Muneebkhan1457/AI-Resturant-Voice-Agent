import streamlit as st
import sqlite3
import json
import pandas as pd
import time
import os

DB_PATH = "mcp_server/orders.db"

st.set_page_config(
    page_title="Zaiqa Restaurant Dashboard",
    page_icon="🍽️",
    layout="wide"
)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_orders(status=None):
    if not os.path.exists(DB_PATH):
        return []
    conn = get_db()
    if status and status != "All":
        rows = conn.execute(
            "SELECT * FROM orders WHERE status = ? ORDER BY timestamp DESC", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM orders ORDER BY timestamp DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_status(order_id, status):
    conn = get_db()
    conn.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
    conn.commit()
    conn.close()

def get_stats():
    if not os.path.exists(DB_PATH):
        return {"total": 0, "pending": 0, "preparing": 0, "out_for_delivery": 0, "delivered": 0, "revenue": 0}
    conn = get_db()
    stats = {}
    stats["total"] = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    stats["pending"] = conn.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
    stats["preparing"] = conn.execute("SELECT COUNT(*) FROM orders WHERE status='preparing'").fetchone()[0]
    stats["out_for_delivery"] = conn.execute("SELECT COUNT(*) FROM orders WHERE status='out_for_delivery'").fetchone()[0]
    stats["delivered"] = conn.execute("SELECT COUNT(*) FROM orders WHERE status='delivered'").fetchone()[0]
    stats["revenue"] = conn.execute("SELECT SUM(total) FROM orders WHERE status='delivered'").fetchone()[0] or 0
    conn.close()
    return stats

# --- UI ---
st.title("🍽️ Zaiqa Restaurant — Order Dashboard")
st.caption("Block 7, Gulshan-e-Iqbal, Karachi | Live Order Management")

# Stats row
stats = get_stats()
col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("Total Orders", stats["total"])
col2.metric("🔴 Pending", stats["pending"])
col3.metric("🟡 Preparing", stats["preparing"])
col4.metric("🔵 Out for Delivery", stats["out_for_delivery"])
col5.metric("🟢 Delivered", stats["delivered"])
col6.metric("💰 Revenue (PKR)", f"Rs. {stats['revenue']:,}")

st.divider()

# Filter
status_filter = st.selectbox("Filter by Status", ["All", "pending", "preparing", "out_for_delivery", "delivered"])

# Orders
orders = get_orders(status_filter)

if not orders:
    st.info("No orders found. Waiting for customer calls...")
else:
    for order in orders:
        status_colors = {
            "pending": "🔴",
            "preparing": "🟡",
            "out_for_delivery": "🔵",
            "delivered": "🟢"
        }
        emoji = status_colors.get(order["status"], "⚪")

        with st.expander(f"{emoji} {order['order_id']} | {order['customer_name']} | Rs. {order['total']:,} | {order['timestamp'][:16]}"):
            col1, col2 = st.columns(2)

            with col1:
                st.markdown(f"**Customer:** {order['customer_name']}")
                st.markdown(f"**Phone:** {order['phone']}")
                st.markdown(f"**Address:** {order['address']}")
                st.markdown(f"**Payment:** {order['payment_method']}")

            with col2:
                st.markdown("**Items Ordered:**")
                try:
                    items = json.loads(order["items"])
                    if isinstance(items, list):
                        for item in items:
                            st.markdown(f"- {item}")
                    else:
                        st.text(order["items"])
                except:
                    st.text(order["items"])
                st.markdown(f"**Total: Rs. {order['total']:,}**")

            # Status update
            new_status = st.selectbox(
                "Update Status",
                ["pending", "preparing", "out_for_delivery", "delivered"],
                index=["pending", "preparing", "out_for_delivery", "delivered"].index(order["status"]),
                key=f"status_{order['order_id']}"
            )
            if st.button(f"Update", key=f"btn_{order['order_id']}"):
                update_status(order["order_id"], new_status)
                st.success(f"Status updated to {new_status}!")
                st.rerun()

# Auto refresh every 10 seconds
st.divider()
st.caption("Dashboard auto-refreshes every 10 seconds")
time.sleep(10)
st.rerun()
