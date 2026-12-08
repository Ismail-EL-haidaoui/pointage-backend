from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class AlertOut(BaseModel):
    id: int
    log_id: int
    type: str
    sent_at: Optional[datetime] = None
    acknowledged: int
    ack_by: Optional[int] = None
    ack_at: Optional[datetime] = None

    class Config:
        from_attributes = True
