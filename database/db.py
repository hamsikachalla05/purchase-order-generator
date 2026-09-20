import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "sql123",
    "database": "purchase_order_generator",
}

conn = None
cur = None


def connect():
    global conn, cur
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor(buffered=True)
    return conn, cur


def get_db():
    global conn, cur
    try:
        if conn is None or not conn.is_connected():
            return connect()
        conn.ping(reconnect=True, attempts=1, delay=0)
        if cur is None:
            cur = conn.cursor(buffered=True)
        return conn, cur
    except Exception:
        return connect()


connect()
