from pydantic import BaseModel
from typing import Optional


class AdminCreate(BaseModel):
    username: str
    password: str
    role: str = "admin"


class AdminOut(BaseModel):
    id: int
    username: str
    role: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None
