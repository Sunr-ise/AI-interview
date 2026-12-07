from __future__ import annotations
from typing import Optional
"""域 G：内容中心"""
from datetime import datetime

from sqlalchemy import BigInteger, String, Integer, SmallInteger, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class QuestionBank(Base, TimestampMixin):
    __tablename__ = "question_bank"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_title: Mapped[str] = mapped_column(String(100), nullable=False)
    industry: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    stage: Mapped[str] = mapped_column(String(20), nullable=False, default="P3")
    question_type: Mapped[str] = mapped_column(String(30), nullable=False, default="professional")
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="middle")
    content: Mapped[str] = mapped_column(String(2000), nullable=False)
    exam_point: Mapped[Optional[str]] = mapped_column(String(300), default=None)
    answer_hint: Mapped[Optional[str]] = mapped_column(Text, default=None)
    tags: Mapped[Optional[str]] = mapped_column(String(300), default=None)
    hot_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)


class ExperiencePost(Base, TimestampMixin):
    __tablename__ = "experience_post"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    company_name: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    job_title: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    industry: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    summary: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[Optional[str]] = mapped_column(String(300), default=None)
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    like_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)


class KnowledgeArticle(Base, TimestampMixin):
    __tablename__ = "knowledge_article"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    dimension_code: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    summary: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[Optional[str]] = mapped_column(String(300), default=None)
    read_minutes: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
