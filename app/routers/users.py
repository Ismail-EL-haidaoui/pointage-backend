import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from app.db.session import get_db
from app.models.user import User
from app.models.enroll_session import EnrollSession
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.routers.auth import get_current_admin, require_admin_role
from app.models.admin import Admin

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=List[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(require_admin_role),
):
    user = User(
        id=str(uuid.uuid4()),
        **payload.model_dump(),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserOut)
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(require_admin_role),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(require_admin_role),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()


@router.get("/{user_id}/enroll-session/{session_id}", response_model=None)
async def get_enroll_session(
    user_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(get_current_admin),
):
    from app.schemas.enroll_session import EnrollSessionOut
    from sqlalchemy import text
    # Use raw SQL to bypass SQLAlchemy identity cache and always get fresh data
    row = await db.execute(
        text("SELECT session, user_id, state, embeddings_count, started_at, ended_at FROM enroll_sessions WHERE session = :sid"),
        {"sid": session_id}
    )
    record = row.mappings().one_or_none()
    if not record or record["user_id"] != user_id:
        raise HTTPException(status_code=404, detail="Session not found")
    return dict(record)

@router.post("/{user_id}/enroll", status_code=status.HTTP_202_ACCEPTED)
async def trigger_enroll(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    _: Admin = Depends(require_admin_role),
):
    from app.mqtt.client import mqtt_client

    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    session_id = str(uuid.uuid4())[:8]
    session = EnrollSession(
        session=session_id,
        user_id=user_id,
        state="pending",
        embeddings_count=0,
    )
    db.add(session)
    await db.commit()
    mqtt_client.publish_enroll_command(session_id, user_id, n_photos=15)
    return {"session": session_id, "status": "pending"}
