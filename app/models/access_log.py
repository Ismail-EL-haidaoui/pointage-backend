from sqlalchemy import Column, Integer, Text, Float, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.base import Base


class AccessLog(Base):
    __tablename__ = "access_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ts = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user_id = Column(Text, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision = Column(Text, nullable=False)  # 'authorized' | 'forbidden' | 'unknown'
    score = Column(Float, nullable=True)
    req_id = Column(Text, nullable=True)
