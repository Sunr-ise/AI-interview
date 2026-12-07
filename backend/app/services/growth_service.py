"""成长档案服务"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..exceptions import err_not_found
from ..models.growth import CapabilitySnapshot
from ..models.interview import InterviewSession
from ..models.report import EvaluationReport
from ..schemas.growth import SnapshotOut, SessionHistoryOut, GrowthStatOut


async def list_snapshots(db: AsyncSession, user_id: int, limit: int = 100) -> list[SnapshotOut]:
    rows = (await db.execute(
        select(CapabilitySnapshot).where(CapabilitySnapshot.user_id == user_id)
        .order_by(CapabilitySnapshot.snapshot_date.desc(), CapabilitySnapshot.id.desc())
        .limit(limit)
    )).scalars().all()
    return [SnapshotOut(
        id=s.id, session_id=s.session_id, report_id=s.report_id,
        job_title=s.job_title, total_score=s.total_score,
        dimension_json=s.dimension_json, weakest_dim=s.weakest_dim,
        snapshot_date=s.snapshot_date,
    ) for s in rows]


async def list_history(db: AsyncSession, user_id: int, limit: int = 100) -> list[SessionHistoryOut]:
    """历史场次（关联报告快照）"""
    rows = (await db.execute(
        select(InterviewSession, EvaluationReport, CapabilitySnapshot)
        .outerjoin(EvaluationReport, EvaluationReport.session_id == InterviewSession.id)
        .outerjoin(CapabilitySnapshot, CapabilitySnapshot.session_id == InterviewSession.id)
        .where(InterviewSession.user_id == user_id, InterviewSession.deleted_at.is_(None))
        .order_by(InterviewSession.started_at.desc())
        .limit(limit)
    )).all()
    return [SessionHistoryOut(
        id=s.id, session_no=s.session_no, persona_code=s.persona_code,
        difficulty=s.difficulty, total_duration_ms=s.total_duration_ms,
        started_at=s.started_at, ended_at=s.ended_at, status=s.status,
        total_score=r.total_score if r else None, grade=r.grade if r else None,
        job_title=cs.job_title if cs else None, question_count=s.question_count,
        report_id=r.id if r else None,
    ) for s, r, cs in rows]


async def get_stats(db: AsyncSession, user_id: int) -> GrowthStatOut:
    rows = (await db.execute(
        select(CapabilitySnapshot).where(CapabilitySnapshot.user_id == user_id)
        .order_by(CapabilitySnapshot.snapshot_date.asc())
    )).scalars().all()
    total = len(rows)
    total_ms = sum(s.total_score for s in rows) if False else 0  # placeholder
    sessions = (await db.execute(
        select(InterviewSession).where(InterviewSession.user_id == user_id)
    )).scalars().all()
    total_ms = sum(s.total_duration_ms for s in sessions)
    avg = sum(float(s.total_score) for s in rows) / total if rows else None
    first = float(rows[0].total_score) if rows else None
    latest = float(rows[-1].total_score) if rows else None
    improvement = (latest - first) if (first is not None and latest is not None) else None
    return GrowthStatOut(
        total_sessions=total, total_duration_ms=total_ms,
        avg_score=avg, first_score=first, latest_score=latest,
        improvement=improvement,
    )
