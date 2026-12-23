from typing import Literal
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=2000
    )


class ChatResponse(BaseModel):

    response: str

    action: Literal[
        "answer",
        "clarify",
        "escalate"
    ]

    confidence: Literal[
        "high",
        "medium",
        "low"
    ]

    sources: list[str] = Field(
        default_factory=list
    )

    ticket_id: str | None = None