from __future__ import annotations
from typing import Optional
"""评估报告 Schema"""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class DimensionScoreOut(BaseModel):
    dimension_code: str
    dimension_name: str
    score: Decimal
    weight: Decimal
    weighted_score: Decimal
    evidence: Optional[str] = None
    comment: Optional[str] = None


class AnnotationOut(BaseModel):
    id: int
    start_ms: int
    end_ms: Optional[int] = None
    annot_type: str
    polarity: int = 2
    severity: int = 2
    excerpt: Optional[str] = None
    comment: str


class QuestionReviewOut(BaseModel):
    id: int
    question_id: int
    stage: Optional[str] = None
    score: Optional[Decimal] = None
    hit_point: Optional[str] = None
    miss_point: Optional[str] = None
    comment: str
    is_highlight: bool = False
    # 关联题目与作答
    question_content: str = ""
    question_exam_point: Optional[str] = None
    answer_transcript: Optional[str] = None
    answer_duration_ms: int = 0
    answer_audio_url: Optional[str] = None
    answer_audio_purged: bool = False
    annotations: list[AnnotationOut] = []


class AnswerReferenceOut(BaseModel):
    id: int
    answer_id: int
    original_excerpt: Optional[str] = None
    optimized_answer: str
    explanation: Optional[str] = None
    is_vip_only: bool = False
    # 关联题面
    question_content: str = ""


class MatchItemOut(BaseModel):
    id: int
    require_name: str
    require_type: str = "skill"
    match_status: str  # matched | partial | missing
    importance: int = 2
    evidence: Optional[str] = None
    advice: Optional[str] = None


class SuggestionOut(BaseModel):
    id: int
    seq: int
    dimension_code: Optional[str] = None
    title: str
    content: str
    priority: int = 2
    action_type: Optional[str] = None


class ReportOut(BaseModel):
    id: int
    report_no: str
    session_id: int
    job_target_id: Optional[int] = None
    total_score: Optional[Decimal] = None
    grade: Optional[str] = None
    match_rate: Optional[Decimal] = None
    summary: Optional[str] = None
    strength_note: Optional[str] = None
    weakness_note: Optional[str] = None
    status: int = 1
    retry_count: int = 0
    fail_reason: Optional[str] = None
    generated_at: Optional[datetime] = None
    dimension_scores: list[DimensionScoreOut] = []
    question_reviews: list[QuestionReviewOut] = []
    references: list[AnswerReferenceOut] = []
    match_items: list[MatchItemOut] = []
    suggestions: list[SuggestionOut] = []


class ExportTaskOut(BaseModel):
    id: int
    biz_type: str
    biz_id: int
    file_url: Optional[str] = None
    status: int = 1
    fail_reason: Optional[str] = None
    finished_at: Optional[datetime] = None


# ----- LLM 返回契约 -----
class FollowupDecision(BaseModel):
    action: str  # follow_up | next_question | next_stage | finish
    question: Optional[str] = None
    exam_point: Optional[str] = None
    reason: Optional[str] = None


class QuestionScore(BaseModel):
    score: float
    hit_point: str = ""
    miss_point: str = ""
    comment: str = ""
    is_highlight: bool = False
    annotations: list[AnnotationOut] = []


class DimensionScore(BaseModel):
    dimension_code: str
    dimension_name: str
    score: float
    evidence: str = ""
    comment: str = ""


class ReferenceResult(BaseModel):
    original_excerpt: str = ""
    optimized_answer: str
    explanation: str = ""
    is_vip_only: bool = False


class MatchResult(BaseModel):
    require_name: str
    require_type: str = "skill"
    match_status: str
    importance: int = 2
    evidence: str = ""
    advice: str = ""
