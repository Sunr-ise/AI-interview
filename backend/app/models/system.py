from __future__ import annotations
from typing import Optional
"""域 H/I：合规运营与系统支撑"""
from datetime import datetime

from sqlalchemy import BigInteger, String, Integer, SmallInteger, Text, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class AdminUser(Base, TimestampMixin):
    __tablename__ = "admin_user"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    real_name: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="operator")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    last_login_ip: Mapped[Optional[str]] = mapped_column(String(64), default=None)


class PromptConfig(Base, TimestampMixin):
    __tablename__ = "prompt_config"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    prompt_key: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    gray_ratio: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    remark: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)


class UserMessage(Base):
    __tablename__ = "user_message"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    msg_type: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    biz_type: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    biz_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    is_read: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class DataDeletionTask(Base, TimestampMixin):
    __tablename__ = "data_deletion_task"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(30), nullable=False)
    target_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    scope_json: Mapped[Optional[dict]] = mapped_column(JSON, default=None)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    execute_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fail_reason: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    operator_type: Mapped[str] = mapped_column(String(20), nullable=False)
    operator_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    target_type: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    target_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    detail: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    ip: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    user_agent: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class SysDict(Base, TimestampMixin):
    __tablename__ = "sys_dict"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    dict_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    dict_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), default=None)


class SysDictItem(Base, TimestampMixin):
    __tablename__ = "sys_dict_item"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    dict_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    item_value: Mapped[str] = mapped_column(String(50), nullable=False)
    item_label: Mapped[str] = mapped_column(String(100), nullable=False)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    enabled: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
