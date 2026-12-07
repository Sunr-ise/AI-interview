from __future__ import annotations
from typing import Optional
"""简历 Schema"""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class EducationItem(BaseModel):
    id: Optional[int] = None
    school_name: str = ""
    major_name: Optional[str] = None
    degree: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[str] = None
    description: Optional[str] = None
    sort_no: int = 0


class ExperienceItem(BaseModel):
    id: Optional[int] = None
    company_name: str = ""
    position_name: Optional[str] = None
    industry: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_internship: bool = False
    description: Optional[str] = None
    sort_no: int = 0


class ProjectItem(BaseModel):
    id: Optional[int] = None
    project_name: str = ""
    role_name: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    tech_stack: Optional[str] = None
    description: Optional[str] = None
    my_contribution: Optional[str] = None
    result_metric: Optional[str] = None
    sort_no: int = 0


class SkillItem(BaseModel):
    id: Optional[int] = None
    skill_name: str
    proficiency: Optional[str] = None
    category: Optional[str] = None
    sort_no: int = 0


class AwardItem(BaseModel):
    id: Optional[int] = None
    award_name: str
    issuer: Optional[str] = None
    award_date: Optional[str] = None
    award_type: str = "award"
    sort_no: int = 0


class ResumeOut(BaseModel):
    id: int
    user_id: int
    resume_name: str
    file_url: str = ""
    file_type: Optional[str] = None
    parse_status: int = 0
    is_default: bool = False
    is_corrected: bool = False
    word_count: Optional[int] = None
    created_at: Optional[datetime] = None
    education: list[EducationItem] = []
    experience: list[ExperienceItem] = []
    project: list[ProjectItem] = []
    skill: list[SkillItem] = []
    award: list[AwardItem] = []


class ResumeListOut(BaseModel):
    id: int
    resume_name: str
    file_type: Optional[str] = None
    parse_status: int = 0
    is_default: bool = False
    word_count: Optional[int] = None
    created_at: Optional[datetime] = None


class ResumeUpdateIn(BaseModel):
    resume_name: Optional[str] = None
    education: list[EducationItem] = []
    experience: list[ExperienceItem] = []
    project: list[ProjectItem] = []
    skill: list[SkillItem] = []
    award: list[AwardItem] = []


class ResumeParsed(BaseModel):
    """LLM 简历解析返回契约"""
    education: list[EducationItem] = []
    experience: list[ExperienceItem] = []
    project: list[ProjectItem] = []
    skill: list[SkillItem] = []
    award: list[AwardItem] = []
    raw_text: str = ""


class DiagnosisIssueOut(BaseModel):
    id: int
    section_type: str
    issue_type: str
    severity: int
    original_text: Optional[str] = None
    problem_desc: str
    suggestion: Optional[str] = None
    rewritten_text: Optional[str] = None
    is_vip_only: bool = False


class DiagnosisOut(BaseModel):
    id: int
    resume_id: int
    total_score: Optional[Decimal] = None
    completeness: Optional[Decimal] = None
    match_score: Optional[Decimal] = None
    expression: Optional[Decimal] = None
    highlight_score: Optional[Decimal] = None
    diagnosis_type: str = "simple"
    summary: Optional[str] = None
    status: int = 1
    issues: list[DiagnosisIssueOut] = []
