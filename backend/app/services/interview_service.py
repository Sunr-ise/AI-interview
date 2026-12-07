"""面试服务：创建场次/获取/结束"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..adapters.factory import get_llm
from ..adapters.pii import mask
from ..exceptions import err_bad_request, err_not_found
from ..models.interview import (
    InterviewSession, InterviewPlanPoint, InterviewStageProgress,
    InterviewQuestion, InterviewPersona, TtsVoice,
)
from ..models.resume import Resume
from ..models.job import JobTarget, JobSkillRequirement
from ..schemas.interview import CreateSessionIn, SessionOut
from ..security import gen_session_no
from .orchestration import stage_rules
from .orchestration.engine import _gen_question_for_plan_point, build_session_out
from .quota_service import check_and_deduct


async def list_personas(db: AsyncSession) -> list[dict]:
    rows = (await db.execute(
        select(InterviewPersona).where(InterviewPersona.enabled == 1)
        .order_by(InterviewPersona.sort_no)
    )).scalars().all()
    return [{"id": p.id, "persona_code": p.persona_code, "persona_name": p.persona_name,
             "description": p.description, "is_vip_only": bool(p.is_vip_only),
             "sort_no": p.sort_no} for p in rows]


async def list_voices(db: AsyncSession) -> list[dict]:
    rows = (await db.execute(
        select(TtsVoice).where(TtsVoice.enabled == 1).order_by(TtsVoice.sort_no)
    )).scalars().all()
    return [{"id": v.id, "voice_code": v.voice_code, "voice_name": v.voice_name,
             "gender": v.gender, "is_vip_only": bool(v.is_vip_only),
             "sort_no": v.sort_no, "sample_url": v.sample_url} for v in rows]


async def create_session(db: AsyncSession, user_id: int, data: CreateSessionIn) -> SessionOut:
    """创建面试场次：额度校验 → 预生成考察点 → 生成首题"""
    # 额度
    quota = await check_and_deduct(db, user_id)
    # 读简历
    resume = await db.get(Resume, data.resume_id)
    if not resume or resume.deleted_at is not None:
        raise err_not_found("简历不存在")
    # 简历摘要
    from .resume_service import get_resume_summary
    resume_summary = await get_resume_summary(db, data.resume_id)
    # 岗位摘要
    job_summary: dict = {"job_title": "", "requirements": []}
    if data.job_target_id:
        from .job_service import get_job_summary
        job_summary = await get_job_summary(db, data.job_target_id)
    # 预生成考察点（针对性训练时聚焦薄弱维度）
    llm = get_llm()
    plan_points_data = await llm.generate_plan_points(
        resume_summary, job_summary, data.difficulty,
        focus_dimensions=data.focus_dimensions or None,
    )
    # 建场次
    total_planned = sum(1 for _ in plan_points_data)
    client_info = dict(data.client_info or {})
    if data.source_report_id:
        client_info["source_report_id"] = data.source_report_id
    if data.focus_dimensions:
        client_info["focus_dimensions"] = data.focus_dimensions
    session = InterviewSession(
        session_no=gen_session_no(), user_id=user_id, resume_id=data.resume_id,
        job_target_id=data.job_target_id, persona_code=data.persona_code,
        difficulty=data.difficulty, voice_code=data.voice_code,
        status=1, current_stage="P1",
        plan_question_count=total_planned, client_info=client_info,
    )
    db.add(session)
    await db.flush()
    # 落库考察点 + 阶段进度
    stage_counts: dict[str, int] = {}
    for pp in plan_points_data:
        db.add(InterviewPlanPoint(
            session_id=session.id, stage=pp["stage"], seq=pp["seq"],
            point_name=pp["point_name"], source=pp.get("source", "general"),
            ref_type=pp.get("ref_type"), ref_id=pp.get("ref_id"),
            status=0,
        ))
        stage_counts[pp["stage"]] = stage_counts.get(pp["stage"], 0) + 1
    for stage in stage_rules.STAGE_ORDER:
        db.add(InterviewStageProgress(
            session_id=session.id, stage=stage,
            stage_name=stage_rules.stage_name(stage),
            planned_count=stage_counts.get(stage, 0),
            status=0,
        ))
    await db.flush()
    # 生成首题（第一个待考察点；专项训练可能从 P2/P3/P4 开始）
    first_point = (await db.execute(
        select(InterviewPlanPoint).where(
            InterviewPlanPoint.session_id == session.id,
            InterviewPlanPoint.status == 0,
        ).order_by(InterviewPlanPoint.stage, InterviewPlanPoint.seq)
    )).scalars().first()
    first_q = None
    if first_point:
        # 激活首题所在阶段（专项训练跳过 P1）
        if first_point.stage != "P1":
            session.current_stage = first_point.stage
            sp_first = (await db.execute(
                select(InterviewStageProgress).where(
                    InterviewStageProgress.session_id == session.id,
                    InterviewStageProgress.stage == first_point.stage,
                )
            )).scalar_one_or_none()
            if sp_first and sp_first.status == 0:
                sp_first.status = 1
                sp_first.started_at = datetime.now()
        first_q = await _gen_question_for_plan_point(db, session, first_point, data.persona_code)
    await db.commit()
    # 返回
    session = await db.get(InterviewSession, session.id)
    return await build_session_out(db, session, first_q)


async def get_session(db: AsyncSession, session_id: int, user_id: int) -> SessionOut:
    session = await db.get(InterviewSession, session_id)
    if not session or session.deleted_at is not None:
        raise err_not_found("面试场次不存在")
    if session.user_id != user_id:
        raise err_bad_request("无权访问该场次")
    # 取最近一题（用于断线重连续面）
    last_q = (await db.execute(
        select(InterviewQuestion).where(InterviewQuestion.session_id == session_id)
        .order_by(InterviewQuestion.seq.desc()).limit(1)
    )).scalars().first()
    return await build_session_out(db, session, last_q if (last_q and not last_q.parent_question_id) else None)


async def finish_session(db: AsyncSession, session_id: int, user_id: int) -> dict:
    """用户主动结束"""
    from .orchestration.engine import finish_session_internal
    session = await db.get(InterviewSession, session_id)
    if not session:
        raise err_not_found("面试场次不存在")
    if session.user_id != user_id:
        raise err_bad_request("无权操作")
    if session.status not in (1,):
        raise err_bad_request("面试已结束")
    out = await finish_session_internal(db, session, "user_exit")
    return {"report_id": out.report_id, "session_status": 2}


async def save_audio_chunk(session_id: int, question_id: int, chunk_index: int,
                            data: bytes) -> dict:
    """保存音频分片（合并）"""
    from ..storage.local import save_audio_file
    # MVP：直接保存整个分片为文件（实际应支持分片合并）
    url, path, expire = await save_audio_file(data, "webm")
    return {"audio_url": url, "chunk_index": chunk_index, "merged": True}
