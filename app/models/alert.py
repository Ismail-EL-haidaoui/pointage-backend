from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.base import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    log_id = Column(Integer, ForeignKey("access_logs.id", ondelete="CASCADE"), nullable=False)
    type = Column(Text, nullable=False)  # 'forbidden' | 'unknown'
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
    acknowledged = Column(Integer, nullable=False, default=0)
    ack_by = Column(Integer, ForeignKey("admins.id"), nullable=True)
    ack_at = Column(DateTime(timezone=True), nullable=True)
