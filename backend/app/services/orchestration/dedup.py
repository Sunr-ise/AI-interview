from __future__ import annotations
from typing import Optional
"""题目去重：同一考察点、同一经历不重复提问"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models.interview import InterviewQuestion


async def asked_exam_points(db: AsyncSession, session_id: int) -> list[str]:
    rows = (await db.execute(
        select(InterviewQuestion.exam_point).where(
            InterviewQuestion.session_id == session_id,
            InterviewQuestion.exam_point.isnot(None),
        )
    )).scalars().all()
    return list(rows)


async def is_duplicate(db: AsyncSession, session_id: int, exam_point: str,
                       ref_type: Optional[str], ref_id: Optional[int]) -> bool:
    """检查是否已问过同考察点或同经历"""
    if exam_point and exam_point in await asked_exam_points(db, session_id):
        return True
    if ref_type and ref_id:
        # 同 ref 已问过的题
        from ...models.interview import InterviewPlanPoint
        covered = (await db.execute(
            select(InterviewPlanPoint).where(
                InterviewPlanPoint.session_id == session_id,
                InterviewPlanPoint.ref_type == ref_type,
                InterviewPlanPoint.ref_id == ref_id,
                InterviewPlanPoint.status == 1,
            )
        )).scalars().all()
        # 如果同经历的考察点已全部覆盖，视为重复
        if covered and len(covered) >= 2:
            return True
    return False
