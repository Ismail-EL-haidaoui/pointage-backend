from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from app.db.session import get_db
from app.models.alert import Alert
from app.schemas.alert import AlertOut
from app.routers.auth import get_current_admin, require_admin_role
from app.models.admin import Admin

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/", response_model=List[AlertOut])
async def list_alerts(
    unacknowledged_only: bool = True,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    query = select(Alert).order_by(Alert.sent_at.desc()).limit(limit).offset(offset)
    if unacknowledged_only:
        query = query.where(Alert.acknowledged == 0)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/{alert_id}/acknowledge", response_model=AlertOut)
async def acknowledge_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_admin: Admin = Depends(require_admin_role),
):
    alert = await db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = 1
    alert.ack_by = current_admin.id
    alert.ack_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(alert)
    return alert
