from sqlalchemy.orm import Session
from app.models import SupportTicket


def create_support_ticket(
    db: Session,
    message: str,
    reason: str,
    customer_id: int | None = None,
    priority: str = "medium"
) -> dict:

    if priority not in {"low", "medium", "high"}:
        raise ValueError("Invalid ticket priority")

    ticket = SupportTicket(
        customer_id=customer_id,
        message=message,
        reason=reason,
        priority=priority,
        status="open"
    )

    try:
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        return {
            "ticket_id": f"TKT-{ticket.id:05d}",
            "status": ticket.status,
            "priority": ticket.priority,
            "reason": ticket.reason
        }

    except Exception:
        db.rollback()
        raise