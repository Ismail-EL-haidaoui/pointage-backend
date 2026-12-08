from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.access_log import AccessLog
from app.models.alert import Alert
from app.models.user import User
from app.routers.auth import get_current_admin
from app.models.admin import Admin

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
async def summary(
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    total_users = await db.execute(select(func.count()).select_from(User))
    enrolled = await db.execute(
        select(func.count()).select_from(User).where(User.face_enrolled == 1)
    )
    today_passages = await db.execute(
        select(func.count())
        .select_from(AccessLog)
        .where(func.date(AccessLog.ts) == func.current_date())
    )
    pending_alerts = await db.execute(
        select(func.count()).select_from(Alert).where(Alert.acknowledged == 0)
    )
    return {
        "total_users": total_users.scalar(),
        "enrolled_users": enrolled.scalar(),
        "today_passages": today_passages.scalar(),
        "pending_alerts": pending_alerts.scalar(),
    }
