"""简历路由：上传/列表/详情/编辑/设默认/诊断"""
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..schemas.resume import ResumeOut, ResumeListOut, ResumeUpdateIn, DiagnosisOut
from ..services import resume_service

router = APIRouter()


@router.get("", response_model=list[ResumeListOut])
async def list_resumes(user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db)):
    return await resume_service.list_resumes(db, user.id)


@router.post("/upload", response_model=ResumeOut)
async def upload_resume(user: Annotated[User, Depends(current_user)],
                        db: AsyncSession = Depends(get_db),
                        file: UploadFile = File(...),
                        resume_name: str = Form(None)):
    """上传简历文件 → 自动解析"""
    content = await file.read()
    ext = (file.filename or "resume.pdf").rsplit(".", 1)[-1].lower()
    if ext not in ("pdf", "doc", "docx", "txt", "md"):
        ext = "pdf"
    out = await resume_service.upload_and_parse(
        db, user.id, resume_name or file.filename or "我的简历", content, ext
    )
    return out


@router.get("/{resume_id}", response_model=ResumeOut)
async def get_resume(resume_id: int, db: AsyncSession = Depends(get_db)):
    return await resume_service.get_resume(db, resume_id)


@router.put("/{resume_id}", response_model=ResumeOut)
async def update_resume(resume_id: int, data: ResumeUpdateIn,
                        db: AsyncSession = Depends(get_db)):
    return await resume_service.update_resume(db, resume_id, data)


@router.post("/{resume_id}/set-default")
async def set_default(resume_id: int, user: Annotated[User, Depends(current_user)],
                     db: AsyncSession = Depends(get_db)):
    await resume_service.set_default(db, user.id, resume_id)
    return ok({"id": resume_id, "is_default": True})


@router.delete("/{resume_id}")
async def delete_resume(resume_id: int, db: AsyncSession = Depends(get_db)):
    await resume_service.delete_resume(db, resume_id)
    return ok({"id": resume_id, "deleted": True})


@router.post("/{resume_id}/reparse", response_model=ResumeOut)
async def reparse_resume(resume_id: int, user: Annotated[User, Depends(current_user)],
                          db: AsyncSession = Depends(get_db)):
    """对存量简历重新抽取结构化数据（修复早期 PDF 解析为空的问题）"""
    return await resume_service.reparse_resume(db, resume_id)


@router.post("/{resume_id}/diagnosis", response_model=DiagnosisOut)
async def diagnose_resume(resume_id: int, user: Annotated[User, Depends(current_user)],
                           db: AsyncSession = Depends(get_db),
                           job_target_id: int = Query(None)):
    """简历诊断"""
    return await resume_service.diagnose(db, resume_id, job_target_id, user.id)


@router.get("/{resume_id}/summary")
async def get_resume_summary(resume_id: int, db: AsyncSession = Depends(get_db)):
    """简历摘要（面试/报告内部使用）"""
    return ok(await resume_service.get_resume_summary(db, resume_id))
