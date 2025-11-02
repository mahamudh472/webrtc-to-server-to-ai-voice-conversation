from typing import Optional, Dict, Any
from datetime import datetime
from sqlmodel import SQLModel, Field, Column
from sqlalchemy import JSON
from uuid import UUID, uuid4


class CallSummary(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    caller_number: str
    caller_name: Optional[str] = None
    intent: Optional[str] = None
    # structured JSON summary from the AI
    summary: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    # next actions suggested by AI (structured)
    next_actions: Optional[str] = None  # Store as JSON string
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
