from datetime import datetime
from database.order_repo import insert_order, insert_order_items

def create_order(items):
    total = sum(i[3] for i in items)
    dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    order_id = insert_order(total, dt)
    insert_order_items(order_id, items)

    return order_id, total, dt
