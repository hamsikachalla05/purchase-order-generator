import os
from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def render_pdf(order_id, items, total, date_time) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    c.setFont("Helvetica-Bold", 18)
    c.drawString(30 * mm, 260 * mm, "Purchase Order")

    c.setFont("Helvetica", 11)
    c.drawString(30 * mm, 250 * mm, f"Order ID: {order_id}")
    c.drawString(30 * mm, 244 * mm, f"Date: {date_time}")

    y = 230 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(30 * mm, y, "Product")
    c.drawString(110 * mm, y, "Price")
    c.drawString(135 * mm, y, "Qty")
    c.drawString(160 * mm, y, "Total")

    y -= 6 * mm
    c.setFont("Helvetica", 11)

    for (p, pr, q, t) in items:
        c.drawString(30 * mm, y, str(p))
        c.drawString(110 * mm, y, f"Rs. {pr}")
        c.drawString(135 * mm, y, str(q))
        c.drawString(160 * mm, y, f"Rs. {t}")
        y -= 7 * mm

    c.setFont("Helvetica-Bold", 12)
    c.drawString(30 * mm, y - 10, f"Grand Total: Rs. {total}")

    c.save()
    return buffer.getvalue()


def save_pdf_invoice(order_id, items, total, date_time):
    filename = f"Order_{order_id}.pdf"
    path = os.path.join(os.getcwd(), filename)
    with open(path, "wb") as fh:
        fh.write(render_pdf(order_id, items, total, date_time))
    return path
