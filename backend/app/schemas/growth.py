from __future__ import annotations
from typing import Optional
"""成长档案 Schema"""
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class SnapshotOut(BaseModel):
    id: int
    session_id: int
    report_id: int
    job_title: Optional[str] = None
    total_score: Decimal
    dimension_json: dict
    weakest_dim: Optional[str] = None
    snapshot_date: date


class SessionHistoryOut(BaseModel):
    id: int
    session_no: str
    persona_code: str
    difficulty: str
    total_duration_ms: int
    started_at: datetime
    ended_at: Optional[datetime] = None
    status: int
    # 关联报告快照
    total_score: Optional[Decimal] = None
    grade: Optional[str] = None
    job_title: Optional[str] = None
    question_count: int = 0
    report_id: Optional[int] = None


class GrowthStatOut(BaseModel):
    total_sessions: int
    total_duration_ms: int
    avg_score: Optional[float] = None
    first_score: Optional[float] = None
    latest_score: Optional[float] = None
    improvement: Optional[float] = None
