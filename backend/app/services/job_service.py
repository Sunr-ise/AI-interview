"""岗位服务"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..exceptions import err_not_found
from ..models.job import JobTarget, JobSkillRequirement
from ..schemas.job import JobTargetIn, JobTargetOut, JobTargetListOut


async def create_job(db: AsyncSession, user_id: int, data: JobTargetIn) -> JobTargetOut:
    job = JobTarget(
        user_id=user_id, job_title=data.job_title, company_name=data.company_name,
        industry=data.industry, city=data.city, salary_range=data.salary_range,
        experience_req=data.experience_req, education_req=data.education_req,
        jd_raw=data.jd_raw, source=data.source,
    )
    db.add(job)
    await db.flush()
    for r in data.requirements:
        db.add(JobSkillRequirement(
            job_target_id=job.id, require_name=r.require_name,
            require_type=r.require_type, importance=r.importance, sort_no=r.sort_no,
        ))
    await db.commit()
    return await _build_job_out(db, job)


async def list_jobs(db: AsyncSession, user_id: int) -> list[JobTargetListOut]:
    rows = (await db.execute(
        select(JobTarget).where(JobTarget.user_id == user_id, JobTarget.deleted_at.is_(None))
        .order_by(JobTarget.created_at.desc())
    )).scalars().all()
    return [JobTargetListOut(
        id=j.id, job_title=j.job_title, company_name=j.company_name,
        industry=j.industry, city=j.city, created_at=j.created_at,
    ) for j in rows]


async def get_job(db: AsyncSession, job_id: int) -> JobTargetOut:
    j = await db.get(JobTarget, job_id)
    if not j or j.deleted_at is not None:
        raise err_not_found("岗位不存在")
    return await _build_job_out(db, j)


async def update_job(db: AsyncSession, job_id: int, data: JobTargetIn) -> JobTargetOut:
    j = await db.get(JobTarget, job_id)
    if not j or j.deleted_at is not None:
        raise err_not_found("岗位不存在")
    for k in ("job_title", "company_name", "industry", "city", "salary_range",
              "experience_req", "education_req", "jd_raw", "source"):
        v = getattr(data, k)
        if v is not None:
            setattr(j, k, v)
    # 更新要求项
    olds = (await db.execute(
        select(JobSkillRequirement).where(JobSkillRequirement.job_target_id == job_id)
    )).scalars().all()
    for o in olds:
        await db.delete(o)
    for r in data.requirements:
        db.add(JobSkillRequirement(
            job_target_id=job_id, require_name=r.require_name,
            require_type=r.require_type, importance=r.importance, sort_no=r.sort_no,
        ))
    await db.commit()
    return await _build_job_out(db, j)


async def delete_job(db: AsyncSession, job_id: int):
    from datetime import datetime
    j = await db.get(JobTarget, job_id)
    if j:
        j.deleted_at = datetime.now()
        await db.commit()


async def _build_job_out(db: AsyncSession, j: JobTarget) -> JobTargetOut:
    reqs = (await db.execute(
        select(JobSkillRequirement).where(JobSkillRequirement.job_target_id == j.id)
        .order_by(JobSkillRequirement.sort_no)
    )).scalars().all()
    return JobTargetOut(
        id=j.id, user_id=j.user_id, job_title=j.job_title,
        company_name=j.company_name, industry=j.industry, city=j.city,
        salary_range=j.salary_range, experience_req=j.experience_req,
        education_req=j.education_req, jd_raw=j.jd_raw, source=j.source,
        created_at=j.created_at,
        requirements=[{"id": r.id, "require_name": r.require_name,
                        "require_type": r.require_type, "importance": r.importance,
                        "sort_no": r.sort_no} for r in reqs],
    )


async def get_job_summary(db: AsyncSession, job_id: int) -> dict:
    out = await _build_job_out(db, await db.get(JobTarget, job_id))
    return out.model_dump()
