from __future__ import annotations
from typing import Optional
"""域 C：简历与目标岗位"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, String, Integer, SmallInteger, Text, Numeric, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, SoftDeleteMixin, TimestampMixin


class Resume(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "resume"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    resume_name: Mapped[str] = mapped_column(String(100), nullable=False, default="我的简历")
    file_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    file_type: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    file_size: Mapped[Optional[int]] = mapped_column(Integer, default=None)
    parse_status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    parse_fail_msg: Mapped[Optional[str]] = mapped_column(String(255), default=None)
    parsed_json: Mapped[Optional[dict]] = mapped_column(JSON, default=None)
    is_default: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    is_corrected: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    word_count: Mapped[Optional[int]] = mapped_column(Integer, default=None)


class ResumeEducation(Base, TimestampMixin):
    __tablename__ = "resume_education"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    school_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    major_name: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    degree: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    start_date: Mapped[Optional[str]] = mapped_column(String(7), default=None)
    end_date: Mapped[Optional[str]] = mapped_column(String(7), default=None)
    gpa: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ResumeExperience(Base, TimestampMixin):
    __tablename__ = "resume_experience"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    position_name: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    industry: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    start_date: Mapped[Optional[str]] = mapped_column(String(7), default=None)
    end_date: Mapped[Optional[str]] = mapped_column(String(7), default=None)
    is_internship: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ResumeProject(Base, TimestampMixin):
    __tablename__ = "resume_project"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    project_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    role_name: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    start_date: Mapped[Optional[str]] = mapped_column(String(7), default=None)
    end_date: Mapped[Optional[str]] = mapped_column(String(7), default=None)
    tech_stack: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)
    my_contribution: Mapped[Optional[str]] = mapped_column(Text, default=None)
    result_metric: Mapped[Optional[str]] = mapped_column(String(500), default=None)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ResumeSkill(Base, TimestampMixin):
    __tablename__ = "resume_skill"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    skill_name: Mapped[str] = mapped_column(String(100), nullable=False)
    proficiency: Mapped[Optional[str]] = mapped_column(String(30), default=None)
    category: Mapped[Optional[str]] = mapped_column(String(50), default=None)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ResumeAward(Base, TimestampMixin):
    __tablename__ = "resume_award"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    award_name: Mapped[str] = mapped_column(String(300), nullable=False)
    issuer: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    award_date: Mapped[Optional[str]] = mapped_column(String(7), default=None)
    award_type: Mapped[str] = mapped_column(String(20), nullable=False, default="award")
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ResumeDiagnosis(Base, TimestampMixin):
    __tablename__ = "resume_diagnosis"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    job_target_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    total_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    completeness: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    match_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    expression: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    highlight_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), default=None)
    diagnosis_type: Mapped[str] = mapped_column(String(20), nullable=False, default="simple")
    summary: Mapped[Optional[str]] = mapped_column(String(1000), default=None)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)


class ResumeDiagnosisIssue(Base):
    __tablename__ = "resume_diagnosis_issue"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    diagnosis_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    section_type: Mapped[str] = mapped_column(String(30), nullable=False)
    section_ref_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    issue_type: Mapped[str] = mapped_column(String(30), nullable=False)
    severity: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    original_text: Mapped[Optional[str]] = mapped_column(Text, default=None)
    problem_desc: Mapped[str] = mapped_column(String(1000), nullable=False)
    suggestion: Mapped[Optional[str]] = mapped_column(Text, default=None)
    rewritten_text: Mapped[Optional[str]] = mapped_column(Text, default=None)
    is_vip_only: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp(), nullable=False)
