from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from app.models.call import CallSummary
from app.db.session import get_session

router = APIRouter()


@router.get("/", response_model=List[CallSummary])
async def list_summaries(db: AsyncSession = Depends(get_session)):
    """Return recent call summaries. In production, add pagination and auth."""
    q = select(CallSummary).order_by(CallSummary.created_at.desc()).limit(100)
    result = await db.execute(q)
    rows = result.scalars().all()
    return rows
