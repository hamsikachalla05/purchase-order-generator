from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from catalog import PRODUCT_MAP, PRODUCTS
from database.order_repo import get_order_items, get_orders
from services.order_service import create_order
from utils.pdf_generator import render_pdf

WEB_DIR = Path(__file__).parent / "web"

app = FastAPI(title="Order Desk")


class CartLine(BaseModel):
    product: str
    quantity: int = Field(gt=0, le=999)


class OrderIn(BaseModel):
    items: list[CartLine]


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/products")
def products():
    return PRODUCTS


@app.get("/api/stats")
def stats():
    rows = get_orders()
    latest = None
    if rows:
        latest = {
            "id": rows[0][0],
            "total": float(rows[0][1]),
            "date_time": str(rows[0][2]),
        }
    return {
        "order_count": len(rows),
        "latest": latest,
        "catalog_count": len(PRODUCTS),
    }


@app.get("/api/orders")
def fetch_orders():
    return [
        {"id": row[0], "total": float(row[1]), "date_time": str(row[2])}
        for row in get_orders()
    ]


@app.get("/api/orders/{order_id}")
def fetch_order_items(order_id: int):
    _require_order(order_id)
    return {
        "id": order_id,
        "items": [
            {
                "product": row[0],
                "price": float(row[1]),
                "quantity": row[2],
                "total": float(row[3]),
            }
            for row in get_order_items(order_id)
        ],
    }


@app.post("/api/orders")
def place_order(payload: OrderIn):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Add at least one item.")

    merged = {}
    for line in payload.items:
        product = PRODUCT_MAP.get(line.product)
        if not product:
            raise HTTPException(status_code=400, detail=f"Unknown product: {line.product}")
        merged[line.product] = merged.get(line.product, 0) + line.quantity

    items = []
    for name, qty in merged.items():
        price = PRODUCT_MAP[name]["price"]
        items.append((name, price, qty, price * qty))

    order_id, total, dt = create_order(items)
    return {
        "id": order_id,
        "total": float(total),
        "date_time": dt,
        "items": [
            {"product": p, "price": pr, "quantity": q, "total": t}
            for p, pr, q, t in items
        ],
    }


@app.get("/api/orders/{order_id}/pdf")
def order_pdf(order_id: int):
    order = _require_order(order_id)
    items = get_order_items(order_id)
    if not items:
        raise HTTPException(status_code=404, detail="This order has no line items.")
    data = render_pdf(order_id, items, order[1], order[2])
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="Order_{order_id}.pdf"'},
    )


def _require_order(order_id: int):
    for row in get_orders():
        if int(row[0]) == int(order_id):
            return row
    raise HTTPException(status_code=404, detail="Order not found.")


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
