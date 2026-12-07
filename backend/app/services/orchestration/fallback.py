from __future__ import annotations
from typing import Optional
"""LLM 失败兜底：从题库取备用题（F6-7）"""
import random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models.content import QuestionBank


async def get_fallback_question(db: AsyncSession, stage: str, difficulty: str,
                                job_title: Optional[str] = None) -> Optional[dict]:
    """从题库取一道备用题"""
    # 先按岗位+阶段匹配
    stmt = select(QuestionBank).where(
        QuestionBank.stage == stage,
        QuestionBank.status == 1,
    )
    if job_title:
        stmt = stmt.where(QuestionBank.job_title.in_([job_title, "通用"]))
    rows = (await db.execute(stmt)).scalars().all()
    if not rows:
        rows = (await db.execute(
            select(QuestionBank).where(QuestionBank.status == 1)
        )).scalars().all()
    if not rows:
        return None
    q = random.choice(rows)
    return {
        "content": q.content,
        "exam_point": q.exam_point or q.question_type,
        "source": "fallback",
        "bank_question_id": q.id,
    }
