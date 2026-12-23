from sqlalchemy.orm import Session
from app.models import Order


def get_order_status(
    db: Session,
    order_number: str,
    customer_id: int
) -> dict | None:

    order = (
        db.query(Order)
        .filter(
            Order.order_number == order_number.strip().upper(),
            Order.customer_id == customer_id
        )
        .first()
    )

    if not order:
        return None

    return {
        "order_number": order.order_number,
        "product": order.product.name,
        "quantity": order.quantity,
        "status": order.status,
        "payment_status": order.payment_status,
        "tracking_number": order.tracking_number,
        "estimated_delivery": order.estimated_delivery,
        "last_updated": (
            order.updated_at.isoformat()
            if order.updated_at else None
        )
    }