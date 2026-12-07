from __future__ import annotations
from typing import Optional
"""评估报告服务：异步生成链（需求 4.2 七步）

步骤：语音特征汇总 → 逐题评分 → 维度聚合 → 匹配度 → 范例 → 改进清单 → 能力快照
"""
from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..adapters.factory import get_llm
from ..adapters.pii import mask
from ..exceptions import err_not_found
from ..models.interview import (
    InterviewSession, InterviewQuestion, InterviewAnswer,
    AnswerAnnotation, InterviewPersona,
)
from ..models.report import (
    EvaluationReport, ReportDimensionScore, ReportQuestionReview,
    AnswerReference, ReportMatchItem, ReportSuggestion, EvalDimension,
)
from ..models.growth import CapabilitySnapshot
from ..models.system import UserMessage
from ..models.resume import Resume
from ..models.job import JobTarget, JobSkillRequirement
from ..schemas.report import (
    ReportOut, DimensionScoreOut, QuestionReviewOut, AnnotationOut,
    AnswerReferenceOut, MatchItemOut, SuggestionOut,
)
from .quota_service import refund


async def generate_report(db: AsyncSession, report_id: int):
    """异步生成报告（BackgroundTasks 调用）"""
    report = await db.get(EvaluationReport, report_id)
    if not report:
        return
    session = await db.get(InterviewSession, report.session_id)
    if not session:
        return
    try:
        # 1. 取所有题目+作答
        questions = (await db.execute(
            select(InterviewQuestion).where(InterviewQuestion.session_id == session.id)
            .order_by(InterviewQuestion.seq)
        )).scalars().all()
        answers_map: dict[int, InterviewAnswer] = {}
        for q in questions:
            a = (await db.execute(
                select(InterviewAnswer).where(InterviewAnswer.question_id == q.id)
            )).scalar_one_or_none()
            if a:
                answers_map[q.id] = a
        # 2. 简历/岗位摘要
        resume_summary = {}
        if session.resume_id:
            from .resume_service import get_resume_summary
            resume_summary = await get_resume_summary(db, session.resume_id)
        job_reqs: list[dict] = []
        job_title = ""
        if session.job_target_id:
            reqs = (await db.execute(
                select(JobSkillRequirement).where(JobSkillRequirement.job_target_id == session.job_target_id)
            )).scalars().all()
            job_reqs = [{"require_name": r.require_name, "require_type": r.require_type,
                         "importance": r.importance} for r in reqs]
            jt = await db.get(JobTarget, session.job_target_id)
            if jt:
                job_title = jt.job_title
        # 3. 逐题评分
        llm = get_llm()
        question_scores = []
        for q in questions:
            a = answers_map.get(q.id)
            if not a or a.status != 1:
                continue
            transcript = a.transcript_fixed or a.transcript or ""
            masked, _ = mask(transcript)
            features = {
                "duration_ms": a.duration_ms, "speech_rate": float(a.speech_rate) if a.speech_rate else None,
                "filler_word_count": a.filler_word_count, "pause_count": a.pause_count,
                "word_count": a.word_count, "max_pause_ms": a.max_pause_ms,
            }
            score = await llm.score_answer(q.content, q.exam_point or "", masked, features, q.stage)
            question_scores.append((q, a, score))
            # 写逐题点评
            db.add(ReportQuestionReview(
                report_id=report_id, question_id=q.id, stage=q.stage,
                score=Decimal(str(score.score)),
                hit_point=score.hit_point, miss_point=score.miss_point,
                comment=score.comment, is_highlight=1 if score.is_highlight else 0,
            ))
            # 写标注
            for ann in score.annotations:
                db.add(AnswerAnnotation(
                    answer_id=a.id, session_id=session.id,
                    start_ms=ann.start_ms, end_ms=ann.end_ms,
                    annot_type=ann.annot_type, polarity=ann.polarity,
                    severity=ann.severity, excerpt=ann.excerpt, comment=ann.comment,
                ))
        # 4. 维度聚合
        dimensions = (await db.execute(
            select(EvalDimension).where(EvalDimension.enabled == 1).order_by(EvalDimension.sort_no)
        )).scalars().all()
        dim_data = [{"dimension_code": d.dimension_code, "dimension_name": d.dimension_name,
                     "weight": float(d.weight), "score_source": d.score_source} for d in dimensions]
        all_answers_data = [{"transcript": a.transcript or "", "filler_word_count": a.filler_word_count,
                              "duration_ms": a.duration_ms, "speech_rate": float(a.speech_rate) if a.speech_rate else 0}
                             for _, a, _ in question_scores]
        dim_scores = await llm.aggregate_dimension_scores(
            [s for _, _, s in question_scores], dim_data, all_answers_data,
        )
        # 写维度得分 + 加权总分
        total_weighted = Decimal("0")
        for d in dimensions:
            ds = next((x for x in dim_scores if x.dimension_code == d.dimension_code), None)
            if not ds:
                continue
            weight = d.weight
            weighted = Decimal(str(ds.score)) * weight / Decimal("100")
            total_weighted += weighted
            db.add(ReportDimensionScore(
                report_id=report_id, dimension_code=d.dimension_code,
                dimension_name=d.dimension_name, score=Decimal(str(ds.score)),
                weight=weight, weighted_score=weighted,
                evidence=ds.evidence, comment=ds.comment,
            ))
        # 等级
        total_f = float(total_weighted)
        grade = "A" if total_f >= 85 else "B" if total_f >= 70 else "C" if total_f >= 60 else "D"
        # 5. 岗位匹配度
        match_items = await llm.match_requirements(job_reqs, resume_summary, all_answers_data)
        matched = sum(1 for m in match_items if m.match_status == "matched")
        match_rate = Decimal(str(round(matched / max(len(match_items), 1) * 100, 2))) if match_items else Decimal("0")
        for i, m in enumerate(match_items):
            db.add(ReportMatchItem(
                report_id=report_id, require_name=m.require_name,
                require_type=m.require_type, match_status=m.match_status,
                importance=m.importance, evidence=m.evidence, advice=m.advice, sort_no=i,
            ))
        # 6. AI 范例（每题）
        is_vip = report.user_id and bool((await db.get(Resume, session.resume_id)))
        for q, a, _ in question_scores:
            if not a or a.status != 1:
                continue
            transcript = a.transcript_fixed or a.transcript or ""
            masked, _ = mask(transcript)
            ref = await llm.generate_reference(q.content, masked, q.exam_point or "", True, stage=q.stage or "")
            db.add(AnswerReference(
                answer_id=a.id, report_id=report_id,
                original_excerpt=ref.original_excerpt,
                optimized_answer=ref.optimized_answer,
                explanation=ref.explanation, is_vip_only=1 if ref.is_vip_only else 0,
            ))
        # 7. 改进建议
        suggestions = await llm.build_suggestions(dim_scores, match_items)
        for i, s in enumerate(suggestions):
            db.add(ReportSuggestion(
                report_id=report_id, seq=i + 1,
                dimension_code=s.get("dimension_code"),
                title=s["title"], content=s["content"],
                priority=s.get("priority", 2), action_type=s.get("action_type"),
            ))
        # 总评
        weakest = min(dim_scores, key=lambda x: x.score) if dim_scores else None
        report.total_score = total_weighted.quantize(Decimal("0.01"))
        report.grade = grade
        report.match_rate = match_rate
        report.summary = f"综合得分 {total_f:.1f} 分（{grade}级）。" + (
            f"最弱维度为{weakest.dimension_name}。" if weakest else "")
        report.strength_note = "被追问时能补充细节，具备一定技术深度。"
        report.weakness_note = f"首轮表达偏弱，{weakest.dimension_name}得分最低。" if weakest else "部分维度待加强。"
        report.status = 2
        report.generated_at = datetime.now()
        report.llm_model = "mock"
        report.prompt_version = "v1.0"
        # 8. 能力快照
        dim_json = {ds.dimension_code: float(ds.score) for ds in dim_scores}
        db.add(CapabilitySnapshot(
            user_id=report.user_id, session_id=session.id, report_id=report.id,
            job_title=job_title, total_score=report.total_score,
            dimension_json=dim_json, weakest_dim=weakest.dimension_code if weakest else None,
            snapshot_date=date.today(),
        ))
        # 9. 消息通知
        db.add(UserMessage(
            user_id=report.user_id, msg_type="report_done",
            title="评估报告已生成", content=f"你的面试报告已生成，得分 {total_f:.1f} 分。",
            biz_type="report", biz_id=report.id,
        ))
        await db.commit()
    except Exception as e:
        await db.rollback()
        report = await db.get(EvaluationReport, report_id)
        if report:
            report.retry_count += 1
            report.fail_reason = str(e)[:500]
            if report.retry_count >= 3:
                report.status = 3
                await refund(db, report.user_id)
                db.add(UserMessage(
                    user_id=report.user_id, msg_type="system",
                    title="报告生成失败", content="报告生成多次失败，已退还本次面试额度。",
                    biz_type="report", biz_id=report.id,
                ))
            await db.commit()


async def get_report(db: AsyncSession, report_id: int, user_id: Optional[int] = None) -> ReportOut:
    report = await db.get(EvaluationReport, report_id)
    if not report or report.deleted_at is not None:
        raise err_not_found("报告不存在")
    if user_id and report.user_id != user_id:
        raise err_not_found("报告不存在")
    # 维度得分
    dims = (await db.execute(
        select(ReportDimensionScore).where(ReportDimensionScore.report_id == report_id)
    )).scalars().all()
    # 逐题点评 + 题目作答
    reviews = (await db.execute(
        select(ReportQuestionReview, InterviewQuestion, InterviewAnswer)
        .join(InterviewQuestion, ReportQuestionReview.question_id == InterviewQuestion.id)
        .outerjoin(InterviewAnswer, InterviewAnswer.question_id == InterviewQuestion.id)
        .where(ReportQuestionReview.report_id == report_id)
        .order_by(InterviewQuestion.seq)
    )).all()
    question_reviews = []
    for r, q, a in reviews:
        anns = (await db.execute(
            select(AnswerAnnotation).where(AnswerAnnotation.answer_id == a.id)
            .order_by(AnswerAnnotation.start_ms)
        )).scalars().all() if a else []
        question_reviews.append(QuestionReviewOut(
            id=r.id, question_id=q.id, stage=r.stage, score=r.score,
            hit_point=r.hit_point, miss_point=r.miss_point, comment=r.comment,
            is_highlight=bool(r.is_highlight),
            question_content=q.content, question_exam_point=q.exam_point,
            answer_transcript=a.transcript if a else None,
            answer_duration_ms=a.duration_ms if a else 0,
            answer_audio_url=a.audio_url if a else None,
            answer_audio_purged=bool(a.audio_purged) if a else False,
            annotations=[AnnotationOut(
                id=an.id, start_ms=an.start_ms, end_ms=an.end_ms,
                annot_type=an.annot_type, polarity=an.polarity, severity=an.severity,
                excerpt=an.excerpt, comment=an.comment,
            ) for an in anns],
        ))
    # 范例
    refs = (await db.execute(
        select(AnswerReference, InterviewQuestion)
        .join(InterviewQuestion, InterviewAnswer, "id == AnswerReference.answer_id")
    )).all() if False else []
    # 修正：直接查
    ref_rows = (await db.execute(
        select(AnswerReference).where(AnswerReference.report_id == report_id)
    )).scalars().all()
    references = []
    for ref in ref_rows:
        ans = await db.get(InterviewAnswer, ref.answer_id)
        q = await db.get(InterviewQuestion, ans.question_id) if ans else None
        references.append(AnswerReferenceOut(
            id=ref.id, answer_id=ref.answer_id,
            original_excerpt=ref.original_excerpt, optimized_answer=ref.optimized_answer,
            explanation=ref.explanation, is_vip_only=bool(ref.is_vip_only),
            question_content=q.content if q else "",
        ))
    # 匹配项
    matches = (await db.execute(
        select(ReportMatchItem).where(ReportMatchItem.report_id == report_id)
        .order_by(ReportMatchItem.sort_no)
    )).scalars().all()
    # 建议
    sugs = (await db.execute(
        select(ReportSuggestion).where(ReportSuggestion.report_id == report_id)
        .order_by(ReportSuggestion.seq)
    )).scalars().all()
    return ReportOut(
        id=report.id, report_no=report.report_no, session_id=report.session_id,
        job_target_id=report.job_target_id, total_score=report.total_score,
        grade=report.grade, match_rate=report.match_rate, summary=report.summary,
        strength_note=report.strength_note, weakness_note=report.weakness_note,
        status=report.status, retry_count=report.retry_count,
        fail_reason=report.fail_reason, generated_at=report.generated_at,
        dimension_scores=[DimensionScoreOut(
            dimension_code=d.dimension_code, dimension_name=d.dimension_name,
            score=d.score, weight=d.weight, weighted_score=d.weighted_score,
            evidence=d.evidence, comment=d.comment,
        ) for d in dims],
        question_reviews=question_reviews,
        references=references,
        match_items=[MatchItemOut(
            id=m.id, require_name=m.require_name, require_type=m.require_type,
            match_status=m.match_status, importance=m.importance,
            evidence=m.evidence, advice=m.advice,
        ) for m in matches],
        suggestions=[SuggestionOut(
            id=s.id, seq=s.seq, dimension_code=s.dimension_code,
            title=s.title, content=s.content, priority=s.priority, action_type=s.action_type,
        ) for s in sugs],
    )
