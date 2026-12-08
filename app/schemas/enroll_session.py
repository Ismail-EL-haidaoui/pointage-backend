from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class EnrollSessionOut(BaseModel):
    session: str
    user_id: str
    state: str
    embeddings_count: int
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None

    class Config:
        from_attributes = True
