from sqlalchemy import Column, Text, Integer, DateTime
from sqlalchemy.sql import func
from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Text, primary_key=True)
    name = Column(Text, nullable=False)
    category = Column(Text, nullable=False)  # 'student' | 'employee'
    status = Column(Text, nullable=False, default="active")  # 'active' | 'suspended'
    face_enrolled = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
