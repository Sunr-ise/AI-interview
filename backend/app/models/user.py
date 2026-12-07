from __future__ import annotations
from typing import Optional
"""域 A：用户与账户"""
from datetime import datetime

from sqlalchemy import BigInteger, String, SmallInteger, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, SoftDeleteMixin, TimestampMixin


class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    phone: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    phone_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[Optional[str]] = mapped_column(String(128), default=None)
    nickname: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    avatar_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="free")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    job_status: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    target_industry: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    birth_year: Mapped[Optional[int]] = mapped_column(SmallInteger, default=None)
    register_channel: Mapped[str] = mapped_column(String(30), nullable=False, default="phone")
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    last_login_ip: Mapped[Optional[str]] = mapped_column(String(64), default=None)


class UserAuth(Base, TimestampMixin):
    __tablename__ = "user_auth"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    auth_type: Mapped[str] = mapped_column(String(20), nullable=False)
    open_id: Mapped[str] = mapped_column(String(128), nullable=False)
    union_id: Mapped[Optional[str]] = mapped_column(String(128), default=None)
    nickname: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    bind_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class SmsVerifyCode(Base):
    __tablename__ = "sms_verify_code"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    phone_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    biz_type: Mapped[str] = mapped_column(String(20), nullable=False, default="login")
    code_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    ip: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    used: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    expire_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class UserConsent(Base, TimestampMixin):
    __tablename__ = "user_consent"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    consent_type: Mapped[str] = mapped_column(String(30), nullable=False)
    granted: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    policy_ver: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    grant_ip: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    grant_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)
    revoke_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
