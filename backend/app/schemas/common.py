from __future__ import annotations
"""公共 Schema：分页、统一响应、枚举"""
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Generic, TypeVar, Optional

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageQuery(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class PageResult(BaseModel, Generic[T]):
    total: int
    page: int
    page_size: int
    list: list[T]


class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: Optional[T] = None


# ----- 枚举(与 sys_dict 对齐) -----
STAGE_ORDER = ["P1", "P2", "P3", "P4", "P5"]
STAGE_NAMES = {
    "P1": "开场与自我介绍",
    "P2": "简历深挖",
    "P3": "专业能力",
    "P4": "行为面试",
    "P5": "反向提问",
}
# 各阶段题量上下限(需求 2.2)
STAGE_LIMITS = {
    "P1": (1, 2),
    "P2": (3, 4),
    "P3": (3, 4),
    "P4": (2, 3),
    "P5": (1, 1),
}


class DimensionScoreOut(BaseModel):
    dimension_code: str
    dimension_name: str
    score: Decimal
    weight: Decimal
    weighted_score: Decimal
    evidence: Optional[str] = None
    comment: Optional[str] = None


class TokenOut(BaseModel):
    token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: int
    nickname: str
    avatar_url: str
    role: str
    job_status: Optional[str] = None
    target_industry: Optional[str] = None
    is_vip: bool = False
    vip_expire_at: Optional[datetime] = None


from .auth import UserOut  # noqa: E402  便于向后引用

TokenOut.model_rebuild()
