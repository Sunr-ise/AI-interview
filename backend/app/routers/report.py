"""报告路由：详情/列表/导出/分享/重试"""
from typing import Annotated

from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..models.report import EvaluationReport
from ..schemas.report import ReportOut
from ..services import report_service

router = APIRouter()


@router.get("/{report_id}", response_model=ReportOut)
async def get_report(report_id: int, user: Annotated[User, Depends(current_user)],
                     db: AsyncSession = Depends(get_db)):
    """获取报告详情"""
    return await report_service.get_report(db, report_id, user.id)


@router.get("")
async def list_reports(user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db),
                       page: int = 1, page_size: int = 20):
    """报告列表"""
    total = (await db.execute(
        select(func.count(EvaluationReport.id)).where(
            EvaluationReport.user_id == user.id,
            EvaluationReport.deleted_at.is_(None),
        )
    )).scalar()
    rows = (await db.execute(
        select(EvaluationReport).where(
            EvaluationReport.user_id == user.id,
            EvaluationReport.deleted_at.is_(None),
        ).order_by(EvaluationReport.created_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )).scalars().all()
    return ok({
        "total": total, "page": page, "page_size": page_size,
        "list": [{"id": r.id, "report_no": r.report_no, "session_id": r.session_id,
                  "total_score": float(r.total_score) if r.total_score else None,
                  "grade": r.grade, "match_rate": float(r.match_rate) if r.match_rate else None,
                  "summary": r.summary, "status": r.status,
                  "generated_at": r.generated_at.isoformat() if r.generated_at else None,
                  "created_at": r.created_at.isoformat() if r.created_at else None}
                 for r in rows],
    })


@router.post("/{report_id}/retry")
async def retry_report(report_id: int, user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db),
                       background_tasks: BackgroundTasks = None):
    """重新生成失败的报告"""
    report = await db.get(EvaluationReport, report_id)
    if not report or report.user_id != user.id:
        from ..exceptions import err_not_found
        raise err_not_found("报告不存在")
    if report.status not in (3,):  # 仅失败可重试
        from ..exceptions import err_bad_request
        raise err_bad_request("仅失败的报告可重试")
    report.status = 1
    report.retry_count = 0
    report.fail_reason = None
    await db.commit()
    background_tasks.add_task(_run_report, report_id)
    return ok({"id": report_id, "status": 1})


@router.post("/{report_id}/share")
async def create_share(report_id: int, user: Annotated[User, Depends(current_user)],
                        db: AsyncSession = Depends(get_db)):
    """生成分享链接"""
    import os, time
    report = await db.get(EvaluationReport, report_id)
    if not report or report.user_id != user.id:
        from ..exceptions import err_not_found
        raise err_not_found("报告不存在")
    from datetime import datetime, timedelta
    token = os.urandom(16).hex()
    report.share_token = token
    report.share_enabled = 1
    report.share_expire_at = datetime.now() + timedelta(days=30)
    await db.commit()
    return ok({"share_token": token, "share_url": f"/share/{token}",
               "expire_at": report.share_expire_at.isoformat()})


@router.get("/share/{token}", response_model=ReportOut)
async def get_shared_report(token: str, db: AsyncSession = Depends(get_db)):
    """通过分享链接查看报告"""
    from datetime import datetime
    report = (await db.execute(
        select(EvaluationReport).where(
            EvaluationReport.share_token == token,
            EvaluationReport.share_enabled == 1,
        )
    )).scalar_one_or_none()
    if not report:
        from ..exceptions import err_not_found
        raise err_not_found("分享链接无效")
    if report.share_expire_at and report.share_expire_at < datetime.now():
        from ..exceptions import err_bad_request
        raise err_bad_request("分享链接已过期")
    return await report_service.get_report(db, report.id, None)


@router.post("/{report_id}/export")
async def export_report(report_id: int, user: Annotated[User, Depends(current_user)],
                         db: AsyncSession = Depends(get_db),
                         background_tasks: BackgroundTasks = None):
    """导出 PDF 报告"""
    report = await db.get(EvaluationReport, report_id)
    if not report or report.user_id != user.id:
        from ..exceptions import err_not_found
        raise err_not_found("报告不存在")
    background_tasks.add_task(_run_export, report_id, user.id)
    return ok({"report_id": report_id, "status": 1, "message": "正在生成 PDF"})


async def _run_report(report_id: int):
    """后台生成报告"""
    from ..database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        await report_service.generate_report(db, report_id)


async def _run_export(report_id: int, user_id: int):
    """后台导出 PDF（Mock：生成占位文本文件）"""
    from ..storage.local import save_pdf_file
    from ..models.growth import ExportTask
    from ..database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        task = ExportTask(
            user_id=user_id, biz_type="report", biz_id=report_id,
            options_json={}, status=1,
        )
        db.add(task)
        await db.flush()
        try:
            report = await db.get(EvaluationReport, report_id)
            content = f"模拟面试报告 #{report.report_no}\n得分: {report.total_score}\n等级: {report.grade}\n\n{report.summary or ''}"
            url, path, expire = await save_pdf_file(content.encode("utf-8"))
            task.file_url = url
            task.file_expire_at = expire
            task.status = 2
            from datetime import datetime
            task.finished_at = datetime.now()
        except Exception as e:
            task.status = 3
            task.fail_reason = str(e)[:500]
        await db.commit()
