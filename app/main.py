
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import (
    FastAPI,
    Depends,
    Request,
    HTTPException
)

from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from pydantic import BaseModel

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine, get_db
from app.schemas import ChatRequest, ChatResponse
from app.agent.orchestrator import SupportAgent

from app.auth import verify_admin

from data.seed_data import seed_data

from app.services.ticket_service import (
    get_all_tickets,
    get_ticket_statistics,
    update_ticket_status
)


# Application lifecycle

@asynccontextmanager
async def lifespan(app: FastAPI):

    seed_data()

    yield


# FastAPI application

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI support agent that knows when to stop.",
    lifespan=lifespan
)


# Static files

app.mount(
    "/static",
    StaticFiles(
        directory=str(settings.BASE_DIR / "static")
    ),
    name="static"
)


# HTML templates

templates = Jinja2Templates(
    directory=str(settings.BASE_DIR / "templates")
)


# Ticket status validation

class TicketStatusRequest(BaseModel):

    status: Literal[
        "open",
        "in_progress",
        "resolved"
    ]


# Customer homepage

@app.get("/", response_class=HTMLResponse)
def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


# Health check

@app.get("/health")
def health_check():

    with engine.connect() as connection:

        connection.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "database": "connected"
    }


# Application information

@app.get("/api/info")
def application_info():

    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


# Customer AI chat

@app.post("/api/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

    # Temporary demo customer identity

    customer_id = 1

    agent = SupportAgent(
        db=db,
        customer_id=customer_id
    )

    return agent.handle_message(
        request.message
    )


# Protected staff dashboard

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    admin: str = Depends(verify_admin)
):

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html"
    )


# Protected ticket listing

@app.get("/api/tickets")
def list_tickets(
    db: Session = Depends(get_db),
    admin: str = Depends(verify_admin)
):

    return get_all_tickets(db)


# Protected dashboard statistics

@app.get("/api/tickets/stats")
def ticket_statistics(
    db: Session = Depends(get_db),
    admin: str = Depends(verify_admin)
):

    return get_ticket_statistics(db)


# Protected ticket status update

@app.patch("/api/tickets/{ticket_id}")
def change_ticket_status(
    ticket_id: int,
    request: TicketStatusRequest,
    db: Session = Depends(get_db),
    admin: str = Depends(verify_admin)
):

    ticket = update_ticket_status(
        db,
        ticket_id,
        request.status
    )

    if ticket is None:

        raise HTTPException(
            status_code=404,
            detail="Support ticket not found"
        )

    return ticket
