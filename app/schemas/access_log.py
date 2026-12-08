from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class AccessLogOut(BaseModel):
    id: int
    ts: datetime
    user_id: Optional[str] = None
    decision: str
    score: Optional[float] = None
    req_id: Optional[str] = None

    class Config:
        from_attributes = True
