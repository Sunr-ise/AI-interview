from __future__ import annotations
from typing import Optional
"""域 D：面试执行"""
from datetime import datetime

from sqlalchemy import BigInteger, String, Integer, SmallInteger, Text, Numeric, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, SoftDeleteMixin, TimestampMixin


class InterviewPersona(Base, TimestampMixin):
    __tablename__ = "interview_persona"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    persona_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    persona_name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    style_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    is_vip_only: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    enabled: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)


class TtsVoice(Base, TimestampMixin):
    __tablename__ = "tts_voice"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    voice_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    voice_name: Mapped[str] = mapped_column(String(50), nullable=False)
    gender: Mapped[str] = mapped_column(String(10), nullable=False, default="male")
    vendor: Mapped[str] = mapped_column(String(30), nullable=False, default="")
    vendor_voice_id: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    sample_url: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    is_vip_only: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    enabled: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)


class InterviewSession(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "interview_session"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    resume_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    job_target_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    persona_code: Mapped[str] = mapped_column(String(30), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="junior")
    voice_code: Mapped[str] = mapped_column(String(30), nullable=False, default="")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    current_stage: Mapped[str] = mapped_column(String(20), nullable=False, default="P1")
    plan_question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    answered_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    end_reason: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    client_info: Mapped[Optional[dict]] = mapped_column(JSON, default=None)
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)


class InterviewPlanPoint(Base, TimestampMixin):
    __tablename__ = "interview_plan_point"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    stage: Mapped[str] = mapped_column(String(20), nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    point_name: Mapped[str] = mapped_column(String(300), nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="general")
    ref_type: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    ref_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    cover_question_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)


class InterviewStageProgress(Base, TimestampMixin):
    __tablename__ = "interview_stage_progress"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    stage: Mapped[str] = mapped_column(String(20), nullable=False)
    stage_name: Mapped[str] = mapped_column(String(50), nullable=False)
    planned_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    actual_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    follow_up_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)


class InterviewQuestion(Base):
    __tablename__ = "interview_question"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    stage: Mapped[str] = mapped_column(String(20), nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    stage_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    parent_question_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    round_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    content: Mapped[str] = mapped_column(String(2000), nullable=False)
    exam_point: Mapped[Optional[str]] = mapped_column(String(300), default=None)
    plan_point_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="ai")
    bank_question_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    llm_model: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    prompt_version: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    generate_cost_ms: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    asked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class InterviewAnswer(Base, TimestampMixin):
    __tablename__ = "interview_answer"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    question_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    input_mode: Mapped[str] = mapped_column(String(10), nullable=False, default="voice")
    audio_url: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    audio_size: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    audio_expire_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    audio_purged: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    transcript: Mapped[Optional[str]] = mapped_column(Text, default=None)
    transcript_fixed: Mapped[Optional[str]] = mapped_column(Text, default=None)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    first_response_ms: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    speech_rate: Mapped[Optional[float]] = mapped_column(Numeric(6, 2), default=None)
    pause_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_pause_ms: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    filler_word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    asr_vendor: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)


class AnswerFillerWord(Base):
    __tablename__ = "answer_filler_word"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    answer_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    word: Mapped[str] = mapped_column(String(30), nullable=False)
    hit_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    positions: Mapped[Optional[list]] = mapped_column(JSON, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)


class AnswerAnnotation(Base):
    __tablename__ = "answer_annotation"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    answer_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    session_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    end_ms: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    annot_type: Mapped[str] = mapped_column(String(30), nullable=False)
    polarity: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    severity: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    excerpt: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    comment: Mapped[str] = mapped_column(String(1000), nullable=False)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)
