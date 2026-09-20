from database.db import get_db


def insert_order(total, date_time):
    conn, cur = get_db()
    cur.execute(
        "INSERT INTO orders (total, date_time) VALUES (%s, %s)",
        (total, date_time),
    )
    conn.commit()
    return cur.lastrowid


def insert_order_items(order_id, items):
    conn, cur = get_db()
    for (p, pr, q, t) in items:
        cur.execute(
            "INSERT INTO order_items (order_id, product, price, quantity, total) VALUES (%s, %s, %s, %s, %s)",
            (order_id, p, pr, q, t),
        )
    conn.commit()


def get_orders():
    _, cur = get_db()
    cur.execute("SELECT id, total, date_time FROM orders ORDER BY id DESC")
    return cur.fetchall()


def get_order_items(order_id):
    _, cur = get_db()
    cur.execute(
        "SELECT product, price, quantity, total FROM order_items WHERE order_id=%s",
        (order_id,),
    )
    return cur.fetchall()
