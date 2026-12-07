from __future__ import annotations
from typing import Optional
"""面试编排引擎：无状态状态机推进器

POST /api/interview/next 是唯一推进点：
  提交作答 → 落库 → LLM 决策(follow_up/next_question/next_stage/finish)
  → 写下一题 → 返回
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...adapters.factory import get_llm
from ...adapters.pii import mask
from ...exceptions import err_bad_request, err_not_found
from ...models.interview import (
    InterviewSession, InterviewPlanPoint, InterviewStageProgress,
    InterviewQuestion, InterviewAnswer, AnswerFillerWord, AnswerAnnotation,
)
from ...models.interview import InterviewPersona
from ...schemas.interview import (
    NextQuestionOut, QuestionOut, StageProgressOut, PlanPointOut,
)
from ...schemas.report import FollowupDecision
from . import stage_rules
from .dedup import asked_exam_points, is_duplicate
from .fallback import get_fallback_question


async def _load_persona_style(db: AsyncSession, persona_code: str) -> str:
    p = (await db.execute(
        select(InterviewPersona).where(InterviewPersona.persona_code == persona_code)
    )).scalar_one_or_none()
    return p.persona_code if p else "guide"


async def _build_plan_point_out(p: InterviewPlanPoint) -> PlanPointOut:
    return PlanPointOut(
        id=p.id, stage=p.stage, seq=p.seq, point_name=p.point_name,
        source=p.source, status=p.status,
    )


async def _build_stage_out(s: InterviewStageProgress) -> StageProgressOut:
    return StageProgressOut(
        stage=s.stage, stage_name=s.stage_name,
        planned_count=s.planned_count, actual_count=s.actual_count,
        follow_up_count=s.follow_up_count, status=s.status,
    )


async def _build_question_out(q: InterviewQuestion) -> QuestionOut:
    return QuestionOut(
        id=q.id, session_id=q.session_id, stage=q.stage, seq=q.seq,
        stage_seq=q.stage_seq, parent_question_id=q.parent_question_id,
        round_no=q.round_no, content=q.content, exam_point=q.exam_point,
        source=q.source, asked_at=q.asked_at,
    )


async def _build_resume_context(
    db: AsyncSession, plan_point: InterviewPlanPoint,
) -> Optional[dict]:
    """根据考察点的简历/JD 引用，组装出题上下文（简历明细）"""
    ref_type = plan_point.ref_type
    ref_id = plan_point.ref_id
    if not ref_type or not ref_id:
        return None
    try:
        if ref_type == "project":
            from ...models.resume import ResumeProject
            p = await db.get(ResumeProject, ref_id)
            if p:
                return {
                    "ref_type": "project",
                    "project_name": p.project_name,
                    "role_name": p.role_name or "",
                    "tech_stack": p.tech_stack or "",
                    "my_contribution": p.my_contribution or "",
                    "result_metric": p.result_metric or "",
                    "description": p.description or "",
                }
        elif ref_type == "experience":
            from ...models.resume import ResumeExperience
            e = await db.get(ResumeExperience, ref_id)
            if e:
                return {
                    "ref_type": "experience",
                    "company_name": e.company_name,
                    "position_name": e.position_name or "",
                    "description": e.description or "",
                }
        elif ref_type == "requirement":
            from ...models.job import JobSkillRequirement
            r = await db.get(JobSkillRequirement, ref_id)
            if r:
                return {
                    "ref_type": "requirement",
                    "require_name": r.require_name,
                    "require_type": r.require_type,
                }
    except Exception:
        return None
    return None


async def _gen_question_for_plan_point(
    db: AsyncSession, session: InterviewSession,
    plan_point: InterviewPlanPoint, persona_style: str,
) -> InterviewQuestion:
    """为指定考察点生成题目（含简历上下文注入 + 去重 + 兜底）"""
    llm = get_llm()
    asked = await asked_exam_points(db, session.id)
    context = await _build_resume_context(db, plan_point)
    try:
        result = await llm.generate_question(
            {"stage": plan_point.stage, "point_name": plan_point.point_name},
            persona_style, session.difficulty, asked,
            context=context,
        )
        # 去重检查
        if await is_duplicate(db, session.id, plan_point.point_name,
                              plan_point.ref_type, plan_point.ref_id):
            # 改用兜底
            fb = await get_fallback_question(db, plan_point.stage, session.difficulty)
            if fb:
                result = fb
    except Exception:
        # LLM 失败兜底
        fb = await get_fallback_question(db, plan_point.stage, session.difficulty)
        if fb:
            result = fb
        else:
            result = {"content": plan_point.point_name, "exam_point": plan_point.point_name,
                      "source": "fallback"}
    # 计算序号
    seq = session.question_count + 1
    # 阶段内序号
    sp = await db.get(InterviewStageProgress, (await db.execute(
        select(InterviewStageProgress).where(
            InterviewStageProgress.session_id == session.id,
            InterviewStageProgress.stage == plan_point.stage,
        )
    )).scalar_one().id) if False else None
    # 简化：直接查
    sp_row = (await db.execute(
        select(InterviewStageProgress).where(
            InterviewStageProgress.session_id == session.id,
            InterviewStageProgress.stage == plan_point.stage,
        )
    )).scalar_one()
    stage_seq = sp_row.actual_count + 1
    q = InterviewQuestion(
        session_id=session.id, stage=plan_point.stage,
        seq=seq, stage_seq=stage_seq,
        round_no=1, content=result["content"],
        exam_point=result.get("exam_point") or plan_point.point_name,
        plan_point_id=plan_point.id,
        source=result.get("source", "ai"),
        bank_question_id=result.get("bank_question_id"),
        llm_model="mock", prompt_version="v1.0",
        asked_at=datetime.now(),
    )
    db.add(q)
    await db.flush()
    # 标记考察点覆盖
    plan_point.status = 1
    plan_point.cover_question_id = q.id
    # 阶段进度
    sp_row.actual_count = stage_seq
    if sp_row.status == 0:
        sp_row.status = 1
        sp_row.started_at = datetime.now()
    # 场次计数
    session.question_count = seq
    session.current_stage = plan_point.stage
    return q


async def advance(db: AsyncSession, session_id: int) -> NextQuestionOut:
    """场次内推进到下一题（无作答提交，用于创建场次后取首题）"""
    session = await db.get(InterviewSession, session_id)
    if not session:
        raise err_not_found("面试场次不存在")
    if session.status != 1:
        raise err_bad_request("面试已结束")
    # 取当前阶段下一个待考察点
    plan_points = (await db.execute(
        select(InterviewPlanPoint).where(
            InterviewPlanPoint.session_id == session_id,
            InterviewPlanPoint.stage == session.current_stage,
            InterviewPlanPoint.status == 0,
        ).order_by(InterviewPlanPoint.seq)
    )).scalars().all()
    persona = await _load_persona_style(db, session.persona_code)
    if plan_points:
        q = await _gen_question_for_plan_point(db, session, plan_points[0], persona)
        await db.commit()
    else:
        # 阶段推进
        return await _advance_to_next_stage(db, session, persona)
    return await _build_out(db, session, q)


async def _advance_to_next_stage(db: AsyncSession, session: InterviewSession,
                                  persona: str) -> NextQuestionOut:
    ns = stage_rules.next_stage(session.current_stage)
    if not ns:
        # 已是最后阶段 → 结束
        return await finish_session_internal(db, session, "normal")
    # 更新当前阶段进度
    cur_sp = (await db.execute(
        select(InterviewStageProgress).where(
            InterviewStageProgress.session_id == session.id,
            InterviewStageProgress.stage == session.current_stage,
        )
    )).scalar_one()
    cur_sp.status = 2
    cur_sp.ended_at = datetime.now()
    # 进入下一阶段
    session.current_stage = ns
    new_sp = (await db.execute(
        select(InterviewStageProgress).where(
            InterviewStageProgress.session_id == session.id,
            InterviewStageProgress.stage == ns,
        )
    )).scalar_one()
    new_sp.status = 1
    new_sp.started_at = datetime.now()
    # 取新阶段考察点
    plan_points = (await db.execute(
        select(InterviewPlanPoint).where(
            InterviewPlanPoint.session_id == session.id,
            InterviewPlanPoint.stage == ns,
            InterviewPlanPoint.status == 0,
        ).order_by(InterviewPlanPoint.seq)
    )).scalars().all()
    if plan_points:
        q = await _gen_question_for_plan_point(db, session, plan_points[0], persona)
        await db.commit()
        return await _build_out(db, session, q, action="next_stage")
    # 该阶段无考察点 → 再推进
    return await _advance_to_next_stage(db, session, persona)


async def submit_answer(
    db: AsyncSession, session_id: int, question_id: int,
    transcript: str, input_mode: str, audio_url: Optional[str],
    audio_size: Optional[int], features: dict,
) -> NextQuestionOut:
    """提交作答 → 落库 → LLM 决策 → 推进"""
    session = await db.get(InterviewSession, session_id)
    if not session:
        raise err_not_found("面试场次不存在")
    if session.status != 1:
        raise err_bad_request("面试已结束")
    question = await db.get(InterviewQuestion, question_id)
    if not question or question.session_id != session_id:
        raise err_not_found("题目不存在")
    # 超时保护
    if session.total_duration_ms > stage_rules.MAX_DURATION_MS:
        return await finish_session_internal(db, session, "timeout")
    # 落库作答
    word_count = len(transcript)
    speech_rate = round(word_count / (features.get("duration_ms", 1) / 60000), 2) if features.get("duration_ms") else None
    answer = InterviewAnswer(
        session_id=session_id, question_id=question_id, user_id=session.user_id,
        input_mode=input_mode, audio_url=audio_url, audio_size=audio_size,
        audio_expire_at=audio_url and (datetime.now()) or None,  # 90天见定时任务
        transcript=transcript, status=1,
        duration_ms=features.get("duration_ms", 0),
        first_response_ms=features.get("first_response_ms"),
        word_count=word_count, speech_rate=speech_rate,
        pause_count=features.get("pause_count", 0),
        max_pause_ms=features.get("max_pause_ms"),
        filler_word_count=features.get("filler_word_count", 0),
        asr_vendor="mock", answered_at=datetime.now(),
    )
    db.add(answer)
    await db.flush()
    # 填充词明细（前端可传）
    if features.get("fillers"):
        for word, count in features["fillers"].items():
            db.add(AnswerFillerWord(answer_id=answer.id, word=word, hit_count=count))
    session.answered_count += 1
    # LLM 决策（脱敏后）
    masked_text, _ = mask(transcript)
    persona = await _load_persona_style(db, session.persona_code)
    llm = get_llm()
    decision: FollowupDecision = await llm.decide_followup(
        masked_text, features.get("duration_ms", 0),
        question.content, question.exam_point or "",
        question.round_no, persona,
    )
    # 路由
    if decision.action == "follow_up" and question.round_no < 3:
        # 追问：新建子题
        seq = session.question_count + 1
        sp = (await db.execute(
            select(InterviewStageProgress).where(
                InterviewStageProgress.session_id == session_id,
                InterviewStageProgress.stage == session.current_stage,
            )
        )).scalar_one()
        sp.follow_up_count += 1
        sp.actual_count += 1
        followup_q = InterviewQuestion(
            session_id=session_id, stage=session.current_stage,
            seq=seq, stage_seq=sp.actual_count,
            parent_question_id=question.id, round_no=question.round_no + 1,
            content=decision.question or "能具体说说吗？",
            exam_point=question.exam_point,
            plan_point_id=question.plan_point_id,
            source="ai", llm_model="mock", prompt_version="v1.0",
            asked_at=datetime.now(),
        )
        db.add(followup_q)
        await db.flush()
        session.question_count = seq
        await db.commit()
        return await _build_out(db, session, followup_q, action="follow_up")
    elif decision.action == "follow_up":
        # 追问上限，强制下一题
        decision.action = "next_question"
    # next_question / next_stage
    # 取当前阶段下一个待考察点
    plan_points = (await db.execute(
        select(InterviewPlanPoint).where(
            InterviewPlanPoint.session_id == session_id,
            InterviewPlanPoint.stage == session.current_stage,
            InterviewPlanPoint.status == 0,
        ).order_by(InterviewPlanPoint.seq)
    )).scalars().all()
    # 判断是否该阶段核心考察点已覆盖
    core_covered = True
    for pp in plan_points:
        if pp.source in ("resume", "jd"):
            core_covered = False
            break
    sp = (await db.execute(
        select(InterviewStageProgress).where(
            InterviewStageProgress.session_id == session_id,
            InterviewStageProgress.stage == session.current_stage,
        )
    )).scalar_one()
    # 达到上限强制推进
    if stage_rules.must_advance_stage(sp.actual_count, session.current_stage):
        return await _advance_to_next_stage(db, session, persona)
    if plan_points:
        # 还有考察点 → 下一题
        if stage_rules.can_advance_stage(sp.actual_count, session.current_stage, core_covered) and \
           decision.action == "next_stage":
            return await _advance_to_next_stage(db, session, persona)
        q = await _gen_question_for_plan_point(db, session, plan_points[0], persona)
        await db.commit()
        return await _build_out(db, session, q)
    # 当前阶段无待考察点 → 推进
    return await _advance_to_next_stage(db, session, persona)


async def finish_session_internal(db: AsyncSession, session: InterviewSession,
                                   reason: str) -> NextQuestionOut:
    """结束场次：状态置为报告生成中，预建报告记录"""
    from ...security import gen_report_no
    from ...models.report import EvaluationReport
    session.status = 2  # 报告生成中
    session.ended_at = datetime.now()
    session.total_duration_ms = int((session.ended_at - session.started_at).total_seconds() * 1000)
    session.end_reason = reason
    # 预建报告
    existing = (await db.execute(
        select(EvaluationReport).where(EvaluationReport.session_id == session.id)
    )).scalar_one_or_none()
    report_id = existing.id if existing else None
    if not existing:
        report = EvaluationReport(
            report_no=gen_report_no(), session_id=session.id,
            user_id=session.user_id, job_target_id=session.job_target_id,
            status=1, retry_count=0,
        )
        db.add(report)
        await db.flush()
        report_id = report.id
    await db.commit()
    out = NextQuestionOut(
        action="finish", stage=session.current_stage,
        stage_name=stage_rules.stage_name(session.current_stage),
        session_status=2, report_id=report_id, reason=reason,
    )
    return out


async def _build_out(db: AsyncSession, session: InterviewSession,
                     question: Optional[InterviewQuestion] = None,
                     action: str = "next_question") -> NextQuestionOut:
    stages = (await db.execute(
        select(InterviewStageProgress).where(InterviewStageProgress.session_id == session.id)
        .order_by(InterviewStageProgress.stage)
    )).scalars().all()
    plan_points = (await db.execute(
        select(InterviewPlanPoint).where(InterviewPlanPoint.session_id == session.id)
        .order_by(InterviewPlanPoint.stage, InterviewPlanPoint.seq)
    )).scalars().all()
    return NextQuestionOut(
        action=action,
        question=await _build_question_out(question) if question else None,
        stage=session.current_stage,
        stage_name=stage_rules.stage_name(session.current_stage),
        session_status=session.status,
        progress=[StageProgressOut(
            stage=s.stage, stage_name=s.stage_name,
            planned_count=s.planned_count, actual_count=s.actual_count,
            follow_up_count=s.follow_up_count, status=s.status,
        ) for s in stages],
        plan_points=[PlanPointOut(
            id=p.id, stage=p.stage, seq=p.seq, point_name=p.point_name,
            source=p.source, status=p.status,
        ) for p in plan_points],
    )


async def build_session_out(db: AsyncSession, session: InterviewSession,
                            first_question: Optional[InterviewQuestion] = None):
    """构建场次详情"""
    from ...schemas.interview import SessionOut
    stages = (await db.execute(
        select(InterviewStageProgress).where(InterviewStageProgress.session_id == session.id)
        .order_by(InterviewStageProgress.stage)
    )).scalars().all()
    plan_points = (await db.execute(
        select(InterviewPlanPoint).where(InterviewPlanPoint.session_id == session.id)
        .order_by(InterviewPlanPoint.stage, InterviewPlanPoint.seq)
    )).scalars().all()
    return SessionOut(
        id=session.id, session_no=session.session_no, user_id=session.user_id,
        resume_id=session.resume_id, job_target_id=session.job_target_id,
        persona_code=session.persona_code, difficulty=session.difficulty,
        voice_code=session.voice_code, status=session.status,
        current_stage=session.current_stage,
        plan_question_count=session.plan_question_count,
        question_count=session.question_count,
        answered_count=session.answered_count,
        total_duration_ms=session.total_duration_ms,
        started_at=session.started_at, ended_at=session.ended_at,
        stages=[await _build_stage_out(s) for s in stages],
        plan_points=[await _build_plan_point_out(p) for p in plan_points],
        first_question=await _build_question_out(first_question) if first_question else None,
    )
