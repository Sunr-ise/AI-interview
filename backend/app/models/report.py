from __future__ import annotations
from typing import Optional
"""域 E：评估与报告"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, String, Integer, SmallInteger, Text, Numeric, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, SoftDeleteMixin, TimestampMixin


class EvalDimension(Base, TimestampMixin):
    __tablename__ = "eval_dimension"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    dimension_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    dimension_name: Mapped[str] = mapped_column(String(50), nullable=False)
    weight: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    score_source: Mapped[str] = mapped_column(String(20), nullable=False, default="llm")
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    enabled: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)


class EvaluationReport(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "evaluation_report"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    report_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    session_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    job_target_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    total_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    grade: Mapped[Optional[str]] = mapped_column(String(5), default=None)
    match_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    summary: Mapped[Optional[str]] = mapped_column(String(2000), default=None)
    strength_note: Mapped[Optional[str]] = mapped_column(String(2000), default=None)
    weakness_note: Mapped[Optional[str]] = mapped_column(String(2000), default=None)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fail_reason: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    llm_model: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    prompt_version: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    share_token: Mapped[Optional[str]] = mapped_column(String(64), default=None)
    share_expire_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    share_enabled: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    generated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)


class ReportDimensionScore(Base):
    __tablename__ = "report_dimension_score"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    dimension_code: Mapped[str] = mapped_column(String(30), nullable=False)
    dimension_name: Mapped[str] = mapped_column(String(50), nullable=False)
    score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    weight: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    weighted_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    evidence: Mapped[Optional[str]] = mapped_column(String(2000), default=None)
    comment: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class ReportQuestionReview(Base):
    __tablename__ = "report_question_review"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    question_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    stage: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    hit_point: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    miss_point: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    comment: Mapped[str] = mapped_column(String(2000), nullable=False)
    is_highlight: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class AnswerReference(Base):
    __tablename__ = "answer_reference"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    answer_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    report_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None, index=True)
    original_excerpt: Mapped[Optional[str]] = mapped_column(Text, default=None)
    optimized_answer: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[Optional[str]] = mapped_column(String(2000), default=None)
    is_vip_only: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class ReportMatchItem(Base):
    __tablename__ = "report_match_item"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    require_name: Mapped[str] = mapped_column(String(200), nullable=False)
    require_type: Mapped[str] = mapped_column(String(20), nullable=False, default="skill")
    match_status: Mapped[str] = mapped_column(String(20), nullable=False)
    importance: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    evidence: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    advice: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class ReportSuggestion(Base):
    __tablename__ = "report_suggestion"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dimension_code: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(String(2000), nullable=False)
    priority: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    action_type: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    action_ref_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)
