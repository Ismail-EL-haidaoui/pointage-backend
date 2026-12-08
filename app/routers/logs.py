from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from app.db.session import get_db
from app.models.access_log import AccessLog
from app.schemas.access_log import AccessLogOut
from app.routers.auth import get_current_admin
from app.models.admin import Admin

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("/", response_model=List[AccessLogOut])
async def list_logs(
    limit: int = Query(50, le=200),
    offset: int = 0,
    decision: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    query = select(AccessLog).order_by(AccessLog.ts.desc()).limit(limit).offset(offset)
    if decision:
        query = query.where(AccessLog.decision == decision)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/today", response_model=List[AccessLogOut])
async def today_logs(
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(AccessLog)
        .where(func.date(AccessLog.ts) == func.current_date())
        .order_by(AccessLog.ts.desc())
    )
    return result.scalars().all()


@router.get("/stats")
async def stats(
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    total = await db.execute(select(func.count()).select_from(AccessLog))
    authorized = await db.execute(
        select(func.count()).select_from(AccessLog).where(AccessLog.decision == "authorized")
    )
    forbidden = await db.execute(
        select(func.count()).select_from(AccessLog).where(AccessLog.decision == "forbidden")
    )
    unknown = await db.execute(
        select(func.count()).select_from(AccessLog).where(AccessLog.decision == "unknown")
    )
    return {
        "total": total.scalar(),
        "authorized": authorized.scalar(),
        "forbidden": forbidden.scalar(),
        "unknown": unknown.scalar(),
    }
