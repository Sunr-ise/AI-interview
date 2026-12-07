from __future__ import annotations
from typing import Optional
"""认证 Schema"""
from datetime import datetime

from pydantic import BaseModel, Field


class SendCodeIn(BaseModel):
    phone: str = Field(..., min_length=11, max_length=11)
    biz_type: str = Field("login", pattern="^(login|register|reset)$")


class RegisterIn(BaseModel):
    phone: str = Field(..., min_length=11, max_length=11)
    password: str = Field(..., min_length=6, max_length=64)
    code: str = Field(..., min_length=4, max_length=6)
    nickname: Optional[str] = None
    consent_recording: bool = False
    consent_resume_process: bool = False


class LoginIn(BaseModel):
    phone: str
    password: str


class AdminLoginIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    nickname: str
    avatar_url: str = ""
    role: str
    job_status: Optional[str] = None
    target_industry: Optional[str] = None
    is_vip: bool = False
    vip_expire_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TokenOut(BaseModel):
    token: str
    token_type: str = "bearer"
    user: UserOut


class AdminTokenOut(BaseModel):
    token: str
    token_type: str = "bearer"
    admin_id: int
    username: str
    real_name: Optional[str]
    role: str
