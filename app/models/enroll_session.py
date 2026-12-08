from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.base import Base


class EnrollSession(Base):
    __tablename__ = "enroll_sessions"

    session = Column(Text, primary_key=True)
    user_id = Column(Text, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    state = Column(Text, nullable=False, default="pending")  # 'pending' | 'capturing' | 'done' | 'failed'
    embeddings_count = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True), nullable=True)
