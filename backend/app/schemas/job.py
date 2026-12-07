from __future__ import annotations
from typing import Optional
"""岗位 Schema"""
from datetime import datetime

from pydantic import BaseModel


class JobSkillReqItem(BaseModel):
    id: Optional[int] = None
    require_name: str
    require_type: str = "skill"
    importance: int = 2
    sort_no: int = 0


class JobTargetIn(BaseModel):
    job_title: str
    company_name: Optional[str] = None
    industry: Optional[str] = None
    city: Optional[str] = None
    salary_range: Optional[str] = None
    experience_req: Optional[str] = None
    education_req: Optional[str] = None
    jd_raw: Optional[str] = None
    source: str = "manual"
    requirements: list[JobSkillReqItem] = []


class JobTargetOut(BaseModel):
    id: int
    user_id: int
    job_title: str
    company_name: Optional[str] = None
    industry: Optional[str] = None
    city: Optional[str] = None
    salary_range: Optional[str] = None
    experience_req: Optional[str] = None
    education_req: Optional[str] = None
    jd_raw: Optional[str] = None
    source: str = "manual"
    created_at: Optional[datetime] = None
    requirements: list[JobSkillReqItem] = []


class JobTargetListOut(BaseModel):
    id: int
    job_title: str
    company_name: Optional[str] = None
    industry: Optional[str] = None
    city: Optional[str] = None
    created_at: Optional[datetime] = None


class JobParsed(BaseModel):
    """LLM JD 解析返回契约"""
    job_title: str = ""
    industry: Optional[str] = None
    experience_req: Optional[str] = None
    education_req: Optional[str] = None
    requirements: list[JobSkillReqItem] = []
