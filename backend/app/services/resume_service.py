from __future__ import annotations
from typing import Optional
"""简历服务：上传/解析/校正/诊断"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..adapters.factory import get_llm
from ..adapters.pii import mask
from ..exceptions import err_bad_request, err_not_found
from ..models.resume import (
    Resume, ResumeEducation, ResumeExperience, ResumeProject,
    ResumeSkill, ResumeAward, ResumeDiagnosis, ResumeDiagnosisIssue,
)
from ..models.membership import UsageQuota
from ..schemas.resume import (
    ResumeOut, ResumeListOut, ResumeParsed, ResumeUpdateIn,
    DiagnosisOut, DiagnosisIssueOut, EducationItem, ExperienceItem,
    ProjectItem, SkillItem, AwardItem,
)
from .quota_service import get_quota
from ..storage.local import save_resume_file


def _extract_resume_text(content: bytes, file_type: str) -> str:
    """从上传文件字节中提取纯文本。

    PDF 是二进制容器，直接 decode 只会得到内部语法（obj/endobj//Type 等），
    中文正文几乎全被 errors='ignore' 丢掉，因此必须走解析库。
    解析库缺失或解析失败时降级为解码，绝不让上传主流程失败。
    """
    if (file_type or "").lower() == "pdf":
        try:
            import io
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            parts = [(p.extract_text() or "") for p in reader.pages[:20]]
            text = "\n".join(parts).strip()
            if text:
                return text
        except Exception:
            pass
    return content.decode("utf-8", errors="ignore")


async def _load_resume_detail(db: AsyncSession, resume_id: int) -> Resume:
    r = await db.get(Resume, resume_id)
    if not r or r.deleted_at is not None:
        raise err_not_found("简历不存在")
    return r


async def _build_resume_out(db: AsyncSession, r: Resume) -> ResumeOut:
    edu = (await db.execute(select(ResumeEducation).where(ResumeEducation.resume_id == r.id).order_by(ResumeEducation.sort_no))).scalars().all()
    exp = (await db.execute(select(ResumeExperience).where(ResumeExperience.resume_id == r.id).order_by(ResumeExperience.sort_no))).scalars().all()
    proj = (await db.execute(select(ResumeProject).where(ResumeProject.resume_id == r.id).order_by(ResumeProject.sort_no))).scalars().all()
    skl = (await db.execute(select(ResumeSkill).where(ResumeSkill.resume_id == r.id).order_by(ResumeSkill.sort_no))).scalars().all()
    awd = (await db.execute(select(ResumeAward).where(ResumeAward.resume_id == r.id).order_by(ResumeAward.sort_no))).scalars().all()
    return ResumeOut(
        id=r.id, user_id=r.user_id, resume_name=r.resume_name,
        file_url=r.file_url, file_type=r.file_type,
        parse_status=r.parse_status, is_default=bool(r.is_default),
        is_corrected=bool(r.is_corrected), word_count=r.word_count,
        created_at=r.created_at,
        education=[EducationItem(**{k: v for k, v in e.__dict__.items() if k in EducationItem.model_fields and not k.startswith("_")}) for e in edu],
        experience=[ExperienceItem(**{k: v for k, v in e.__dict__.items() if k in ExperienceItem.model_fields and not k.startswith("_")}) for e in exp],
        project=[ProjectItem(**{k: v for k, v in p.__dict__.items() if k in ProjectItem.model_fields and not k.startswith("_")}) for p in proj],
        skill=[SkillItem(**{k: v for k, v in s.__dict__.items() if k in SkillItem.model_fields and not k.startswith("_")}) for s in skl],
        award=[AwardItem(**{k: v for k, v in a.__dict__.items() if k in AwardItem.model_fields and not k.startswith("_")}) for a in awd],
    )


def _model_fields(model_cls) -> set:
    return set(model_cls.model_fields.keys())


async def list_resumes(db: AsyncSession, user_id: int) -> list[ResumeListOut]:
    rows = (await db.execute(
        select(Resume).where(Resume.user_id == user_id, Resume.deleted_at.is_(None))
        .order_by(Resume.created_at.desc())
    )).scalars().all()
    return [ResumeListOut(
        id=r.id, resume_name=r.resume_name, file_type=r.file_type,
        parse_status=r.parse_status, is_default=bool(r.is_default),
        word_count=r.word_count, created_at=r.created_at,
    ) for r in rows]


async def upload_and_parse(db: AsyncSession, user_id: int, filename: str,
                            content: bytes, file_type: str = "pdf") -> ResumeOut:
    """上传简历 → 解析 → 落库结构化"""
    # 存文件
    url, path = await save_resume_file(content, file_type)
    # 解析（PDF 需先经解析库抽文本，否则拿到的是二进制乱码）
    text = _extract_resume_text(content, file_type)[:8000]
    masked, _ = mask(text)
    llm = get_llm()
    parsed: ResumeParsed = await llm.parse_resume(masked)
    # 建简历主记录
    word_count = len(text)
    resume = Resume(
        user_id=user_id, resume_name=filename or "我的简历",
        file_url=url, file_type=file_type, file_size=len(content),
        parse_status=2, parsed_json=parsed.model_dump(),
        is_default=0, is_corrected=0, word_count=word_count,
    )
    db.add(resume)
    await db.flush()
    # 落库结构化子表
    for e in parsed.education:
        db.add(ResumeEducation(resume_id=resume.id, **{k: v for k, v in e.model_dump().items() if k != "id"}))
    for e in parsed.experience:
        db.add(ResumeExperience(resume_id=resume.id, **{k: v for k, v in e.model_dump().items() if k != "id"}))
    for p in parsed.project:
        db.add(ResumeProject(resume_id=resume.id, **{k: v for k, v in p.model_dump().items() if k != "id"}))
    for s in parsed.skill:
        db.add(ResumeSkill(resume_id=resume.id, **{k: v for k, v in s.model_dump().items() if k != "id"}))
    for a in parsed.award:
        db.add(ResumeAward(resume_id=resume.id, **{k: v for k, v in a.model_dump().items() if k != "id"}))
    await db.commit()
    return await _build_resume_out(db, resume)


async def reparse_resume(db: AsyncSession, resume_id: int) -> ResumeOut:
    """对已上传的简历重新抽取结构化数据（不要求用户重新上传）。

    用于历史简历修复：早期 PDF 未经解析库直接解码，结构化子表为空，
    导致出题回落中性兜底题。重解析后覆盖子表并刷新 parsed_json。
    """
    from ..config import settings
    from sqlalchemy import delete as sa_delete

    r = await _load_resume_detail(db, resume_id)
    if not r.file_url:
        raise err_bad_request("该简历没有关联文件，无法重解析")

    # file_url 形如 /static/resume/xxx.pdf，反推本地路径
    rel = r.file_url.split("/static/", 1)[-1] if "/static/" in r.file_url else ""
    path = settings.storage_path / rel if rel else None
    if not path or not path.exists():
        raise err_bad_request("简历原文件已丢失，请重新上传")

    content = path.read_bytes()
    text = _extract_resume_text(content, r.file_type or "pdf")[:8000]
    masked, _ = mask(text)
    parsed = await get_llm().parse_resume(masked)

    # 覆盖结构化子表
    for model in (ResumeEducation, ResumeExperience, ResumeProject,
                  ResumeSkill, ResumeAward):
        await db.execute(sa_delete(model).where(model.resume_id == resume_id))
    for e in parsed.education:
        db.add(ResumeEducation(resume_id=resume_id,
                               **{k: v for k, v in e.model_dump().items() if k != "id"}))
    for e in parsed.experience:
        db.add(ResumeExperience(resume_id=resume_id,
                                **{k: v for k, v in e.model_dump().items() if k != "id"}))
    for p in parsed.project:
        db.add(ResumeProject(resume_id=resume_id,
                             **{k: v for k, v in p.model_dump().items() if k != "id"}))
    for s in parsed.skill:
        db.add(ResumeSkill(resume_id=resume_id,
                           **{k: v for k, v in s.model_dump().items() if k != "id"}))
    for a in parsed.award:
        db.add(ResumeAward(resume_id=resume_id,
                           **{k: v for k, v in a.model_dump().items() if k != "id"}))

    r.parsed_json = parsed.model_dump()
    r.parse_status = 2
    r.parse_fail_msg = None
    r.word_count = len(text)
    await db.commit()
    return await _build_resume_out(db, r)


async def get_resume(db: AsyncSession, resume_id: int) -> ResumeOut:
    r = await _load_resume_detail(db, resume_id)
    return await _build_resume_out(db, r)


async def update_resume(db: AsyncSession, resume_id: int, data: ResumeUpdateIn) -> ResumeOut:
    """人工校正：覆盖子表"""
    r = await _load_resume_detail(db, resume_id)
    if data.resume_name:
        r.resume_name = data.resume_name
    # 删旧子表
    for cls in (ResumeEducation, ResumeExperience, ResumeProject, ResumeSkill, ResumeAward):
        await db.execute(
            select(cls).where(cls.resume_id == resume_id)
        )
        olds = (await db.execute(select(cls).where(cls.resume_id == resume_id))).scalars().all()
        for o in olds:
            await db.delete(o)
    # 写新子表
    for e in data.education:
        db.add(ResumeEducation(resume_id=resume_id, **e.model_dump(exclude={"id"})))
    for e in data.experience:
        db.add(ResumeExperience(resume_id=resume_id, **e.model_dump(exclude={"id"})))
    for p in data.project:
        db.add(ResumeProject(resume_id=resume_id, **p.model_dump(exclude={"id"})))
    for s in data.skill:
        db.add(ResumeSkill(resume_id=resume_id, **s.model_dump(exclude={"id"})))
    for a in data.award:
        db.add(ResumeAward(resume_id=resume_id, **a.model_dump(exclude={"id"})))
    r.is_corrected = 1
    await db.commit()
    return await _build_resume_out(db, r)


async def set_default(db: AsyncSession, user_id: int, resume_id: int):
    others = (await db.execute(
        select(Resume).where(Resume.user_id == user_id, Resume.id != resume_id)
    )).scalars().all()
    for o in others:
        o.is_default = 0
    r = await _load_resume_detail(db, resume_id)
    r.is_default = 1
    await db.commit()


async def delete_resume(db: AsyncSession, resume_id: int):
    r = await _load_resume_detail(db, resume_id)
    r.deleted_at = datetime.now()
    await db.commit()


async def get_resume_summary(db: AsyncSession, resume_id: int) -> dict:
    """供面试/报告使用的简历摘要"""
    out = await _build_resume_out(db, await _load_resume_detail(db, resume_id))
    return out.model_dump()


async def diagnose(db: AsyncSession, resume_id: int, job_target_id: Optional[int],
                   user_id: int) -> DiagnosisOut:
    """简历诊断"""
    resume = await _load_resume_detail(db, resume_id)
    summary = await get_resume_summary(db, resume_id)
    # 岗位要求
    job_reqs: list[dict] = []
    if job_target_id:
        from ..models.job import JobSkillRequirement
        reqs = (await db.execute(
            select(JobSkillRequirement).where(JobSkillRequirement.job_target_id == job_target_id)
        )).scalars().all()
        job_reqs = [{"require_name": r.require_name, "require_type": r.require_type,
                     "importance": r.importance} for r in reqs]
    # 会员判定
    quota = await get_quota(db, user_id)
    is_vip = bool(quota.is_vip) or resume.user.role == "vip" if hasattr(resume, "user") else bool(quota.is_vip)
    llm = get_llm()
    result = await llm.diagnose_resume(summary, job_reqs, is_vip)
    # 落库
    diag = ResumeDiagnosis(
        resume_id=resume_id, user_id=user_id, job_target_id=job_target_id,
        total_score=Decimal(str(result.get("total_score", 72))),
        completeness=Decimal(str(result.get("completeness", 80))),
        match_score=Decimal(str(result.get("match_score", 68))),
        expression=Decimal(str(result.get("expression", 65))),
        highlight_score=Decimal(str(result.get("highlight_score", 60))),
        diagnosis_type="full" if is_vip else "simple",
        summary=result.get("summary", ""), status=2,
    )
    db.add(diag)
    await db.flush()
    for i, issue in enumerate(result.get("issues", [])):
        db.add(ResumeDiagnosisIssue(
            diagnosis_id=diag.id, section_type=issue.get("section_type", "global"),
            section_ref_id=issue.get("section_ref_id"),
            issue_type=issue.get("issue_type", "no_quantify"),
            severity=issue.get("severity", 2),
            original_text=issue.get("original_text"),
            problem_desc=issue.get("problem_desc", ""),
            suggestion=issue.get("suggestion"),
            rewritten_text=issue.get("rewritten_text"),
            is_vip_only=1 if issue.get("is_vip_only") else 0,
            sort_no=i,
        ))
    await db.commit()
    # 返回
    issues = (await db.execute(
        select(ResumeDiagnosisIssue).where(ResumeDiagnosisIssue.diagnosis_id == diag.id)
        .order_by(ResumeDiagnosisIssue.sort_no)
    )).scalars().all()
    return DiagnosisOut(
        id=diag.id, resume_id=resume_id,
        total_score=diag.total_score, completeness=diag.completeness,
        match_score=diag.match_score, expression=diag.expression,
        highlight_score=diag.highlight_score,
        diagnosis_type=diag.diagnosis_type, summary=diag.summary, status=diag.status,
        issues=[DiagnosisIssueOut(
            id=i.id, section_type=i.section_type, issue_type=i.issue_type,
            severity=i.severity, original_text=i.original_text,
            problem_desc=i.problem_desc, suggestion=i.suggestion,
            rewritten_text=i.rewritten_text, is_vip_only=bool(i.is_vip_only),
        ) for i in issues],
    )
