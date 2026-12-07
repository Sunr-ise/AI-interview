from __future__ import annotations
from typing import Optional
"""内容中心 Schema"""
from datetime import datetime

from pydantic import BaseModel


class QuestionBankOut(BaseModel):
    id: int
    job_title: str
    industry: Optional[str] = None
    stage: str
    question_type: str
    difficulty: str
    content: str
    exam_point: Optional[str] = None
    answer_hint: Optional[str] = None
    tags: Optional[str] = None
    hot_score: int = 0


class ExperiencePostOut(BaseModel):
    id: int
    title: str
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    industry: Optional[str] = None
    summary: Optional[str] = None
    content: str
    tags: Optional[str] = None
    view_count: int = 0
    like_count: int = 0
    published_at: Optional[datetime] = None


class KnowledgeArticleOut(BaseModel):
    id: int
    title: str
    category: str
    dimension_code: Optional[str] = None
    summary: Optional[str] = None
    content: str
    tags: Optional[str] = None
    read_minutes: Optional[int] = None
    view_count: int = 0
    published_at: Optional[datetime] = None
