from __future__ import annotations
from typing import Optional
"""域 F：成长档案与导出"""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, String, Integer, SmallInteger, Date, DateTime, JSON, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class CapabilitySnapshot(Base):
    __tablename__ = "capability_snapshot"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    session_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    report_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    job_title: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    total_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    dimension_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    weakest_dim: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class ExportTask(Base):
    __tablename__ = "export_task"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    biz_type: Mapped[str] = mapped_column(String(20), nullable=False, default="report")
    biz_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_url: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    file_expire_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    options_json: Mapped[Optional[dict]] = mapped_column(JSON, default=None)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    fail_reason: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)
