from __future__ import annotations
from typing import Optional
"""域 C 续：目标岗位"""
from sqlalchemy import BigInteger, String, Integer, SmallInteger, Text, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, SoftDeleteMixin, TimestampMixin


class JobTarget(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "job_target"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    job_title: Mapped[str] = mapped_column(String(100), nullable=False)
    company_name: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    industry: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    city: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    salary_range: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    experience_req: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    education_req: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    jd_raw: Mapped[Optional[str]] = mapped_column(Text, default=None)
    jd_parsed_json: Mapped[Optional[dict]] = mapped_column(JSON, default=None)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="manual")
    preset_job_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)


class JobSkillRequirement(Base):
    __tablename__ = "job_skill_requirement"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_target_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    require_name: Mapped[str] = mapped_column(String(200), nullable=False)
    require_type: Mapped[str] = mapped_column(String(20), nullable=False, default="skill")
    importance: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)
