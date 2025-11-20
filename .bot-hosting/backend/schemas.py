from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from .models import BotLanguage, BotStatus


class UserBase(BaseModel):
    username: str = Field(..., min_length=3)
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class UserRead(UserBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BotBase(BaseModel):
    name: str
    language: BotLanguage
    entrypoint: str
    working_dir: str


class BotCreate(BotBase):
    token: Optional[str] = None


class BotUpdate(BaseModel):
    name: Optional[str] = None
    language: Optional[BotLanguage] = None
    entrypoint: Optional[str] = None
    working_dir: Optional[str] = None
    token: Optional[str] = None


class BotProcessRead(BaseModel):
    pid: Optional[int]
    status: BotStatus
    last_started_at: Optional[datetime]
    last_stopped_at: Optional[datetime]
    log_file_path: Optional[str]

    class Config:
        orm_mode = True


class BotRead(BotBase):
    id: int
    user_id: int
    created_at: datetime
    process: Optional[BotProcessRead]

    class Config:
        orm_mode = True
