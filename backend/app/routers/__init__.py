"""API 路由聚合"""
from fastapi import APIRouter

from . import (
    auth, user, resume, job, interview, report,
    growth, content, membership, compliance, admin, common,
)

api_router = APIRouter()
api_router.include_router(common.router, tags=["common"])
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(user.router, prefix="/user", tags=["用户"])
api_router.include_router(resume.router, prefix="/resume", tags=["简历"])
api_router.include_router(job.router, prefix="/job", tags=["岗位"])
api_router.include_router(interview.router, prefix="/interview", tags=["面试"])
api_router.include_router(report.router, prefix="/report", tags=["报告"])
api_router.include_router(growth.router, prefix="/growth", tags=["成长档案"])
api_router.include_router(content.router, prefix="/content", tags=["内容中心"])
api_router.include_router(membership.router, prefix="/membership", tags=["会员"])
api_router.include_router(compliance.router, prefix="/compliance", tags=["合规"])
api_router.include_router(admin.router, prefix="/admin", tags=["管理后台"])
