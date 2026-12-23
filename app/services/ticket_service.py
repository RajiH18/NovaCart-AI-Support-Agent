from sqlalchemy.orm import Session
from app.models import SupportTicket


def serialize_ticket(ticket):

    return {
        "ticket_id": f"TKT-{ticket.id:05d}",
        "id": ticket.id,
        "customer_id": ticket.customer_id,
        "message": ticket.message,
        "reason": ticket.reason,
        "priority": ticket.priority,
        "status": ticket.status,
        "created_at": ticket.created_at.isoformat()
    }


def get_all_tickets(db: Session):

    tickets = (
        db.query(SupportTicket)
        .order_by(SupportTicket.created_at.desc())
        .all()
    )

    return [
        serialize_ticket(ticket)
        for ticket in tickets
    ]


def get_ticket_statistics(db: Session):

    tickets = db.query(SupportTicket).all()

    return {
        "total": len(tickets),

        "open": sum(
            t.status == "open"
            for t in tickets
        ),

        "in_progress": sum(
            t.status == "in_progress"
            for t in tickets
        ),

        "resolved": sum(
            t.status == "resolved"
            for t in tickets
        ),

        "high_priority": sum(
            t.priority == "high"
            and t.status != "resolved"
            for t in tickets
        )
    }


def update_ticket_status(
    db: Session,
    ticket_id: int,
    status: str
):

    allowed_statuses = {
        "open",
        "in_progress",
        "resolved"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid ticket status")

    ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id
    ).first()

    if not ticket:
        return None

    try:

        ticket.status = status

        db.commit()
        db.refresh(ticket)

        return serialize_ticket(ticket)

    except Exception:

        db.rollback()
        raise