from __future__ import annotations
from typing import Optional
"""面试 Schema"""
from datetime import datetime

from pydantic import BaseModel


class PersonaOut(BaseModel):
    id: int
    persona_code: str
    persona_name: str
    description: Optional[str] = None
    is_vip_only: bool = False
    sort_no: int = 0


class VoiceOut(BaseModel):
    id: int
    voice_code: str
    voice_name: str
    gender: str
    is_vip_only: bool = False
    sort_no: int = 0
    sample_url: Optional[str] = None


class CreateSessionIn(BaseModel):
    resume_id: int
    job_target_id: Optional[int] = None
    persona_code: str = "guide"
    difficulty: str = "junior"
    voice_code: str = "female_warm"
    client_info: Optional[dict] = None
    # 针对性训练：聚焦的薄弱维度 + 来源报告
    focus_dimensions: Optional[list[str]] = None
    source_report_id: Optional[int] = None


class PlanPointOut(BaseModel):
    id: int
    stage: str
    seq: int
    point_name: str
    source: str = "general"
    status: int = 0


class StageProgressOut(BaseModel):
    stage: str
    stage_name: str
    planned_count: int
    actual_count: int
    follow_up_count: int = 0
    status: int = 0


class QuestionOut(BaseModel):
    id: int
    session_id: int
    stage: str
    seq: int
    stage_seq: int = 0
    parent_question_id: Optional[int] = None
    round_no: int = 1
    content: str
    exam_point: Optional[str] = None
    source: str = "ai"
    asked_at: Optional[datetime] = None


class SpeechFeatures(BaseModel):
    duration_ms: int = 0
    first_response_ms: Optional[int] = None
    word_count: int = 0
    speech_rate: Optional[float] = None
    pause_count: int = 0
    max_pause_ms: Optional[int] = None
    filler_word_count: int = 0


class SubmitAnswerIn(BaseModel):
    question_id: int
    transcript: str = ""
    input_mode: str = "voice"
    audio_url: Optional[str] = None
    audio_size: Optional[int] = None
    features: SpeechFeatures = SpeechFeatures()


class NextQuestionOut(BaseModel):
    """提交作答后返回：下一题或结束信号"""
    action: str  # follow_up | next_question | next_stage | finish
    question: Optional[QuestionOut] = None
    stage: Optional[str] = None
    stage_name: Optional[str] = None
    session_status: int = 1
    progress: list[StageProgressOut] = []
    plan_points: list[PlanPointOut] = []
    report_id: Optional[int] = None
    reason: Optional[str] = None


class SessionOut(BaseModel):
    id: int
    session_no: str
    user_id: int
    resume_id: int
    job_target_id: Optional[int] = None
    persona_code: str
    difficulty: str
    voice_code: str
    status: int
    current_stage: str
    plan_question_count: int = 0
    question_count: int = 0
    answered_count: int = 0
    total_duration_ms: int = 0
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    stages: list[StageProgressOut] = []
    plan_points: list[PlanPointOut] = []
    first_question: Optional[QuestionOut] = None
