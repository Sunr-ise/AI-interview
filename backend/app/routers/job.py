"""岗位路由"""
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..schemas.job import JobTargetIn, JobTargetOut, JobTargetListOut
from ..services import job_service

router = APIRouter()


@router.get("", response_model=list[JobTargetListOut])
async def list_jobs(user: Annotated[User, Depends(current_user)],
                     db: AsyncSession = Depends(get_db)):
    return await job_service.list_jobs(db, user.id)


@router.post("", response_model=JobTargetOut)
async def create_job(user: Annotated[User, Depends(current_user)],
                     data: JobTargetIn, db: AsyncSession = Depends(get_db)):
    return await job_service.create_job(db, user.id, data)


@router.get("/{job_id}", response_model=JobTargetOut)
async def get_job(job_id: int, db: AsyncSession = Depends(get_db)):
    return await job_service.get_job(db, job_id)


@router.put("/{job_id}", response_model=JobTargetOut)
async def update_job(job_id: int, data: JobTargetIn,
                      db: AsyncSession = Depends(get_db)):
    return await job_service.update_job(db, job_id, data)


@router.delete("/{job_id}")
async def delete_job(job_id: int, db: AsyncSession = Depends(get_db)):
    await job_service.delete_job(db, job_id)
    return ok({"id": job_id, "deleted": True})


@router.post("/parse-jd")
async def parse_jd(jd_text: str, db: AsyncSession = Depends(get_db)):
    """JD 自动解析为结构化要求项"""
    from ..adapters.factory import get_llm
    llm = get_llm()
    parsed = await llm.parse_jd(jd_text)
    return ok(parsed.model_dump() if hasattr(parsed, "model_dump") else parsed)
