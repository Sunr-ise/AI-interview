from __future__ import annotations
"""认证路由：验证码/注册/登录/管理员登录"""
from typing import Annotated, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user, current_admin
from ..exceptions import ok
from ..models.user import User
from ..models.system import AdminUser
from ..schemas.auth import (
    SendCodeIn, RegisterIn, LoginIn, AdminLoginIn, UserOut, TokenOut, AdminTokenOut,
)
from ..security import create_access_token, hash_password, verify_password
from ..services import auth_service
from ..services.quota_service import get_quota

router = APIRouter()


def _client_ip(request: Request) -> Optional[str]:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else None


@router.post("/sms/send")
async def send_sms(data: SendCodeIn, db: AsyncSession = Depends(get_db), request: Request = None):
    """发送验证码"""
    result = await auth_service.send_code(db, data.phone, data.biz_type, _client_ip(request))
    return ok(result)


@router.post("/register", response_model=TokenOut)
async def register(data: RegisterIn, db: AsyncSession = Depends(get_db), request: Request = None):
    """注册"""
    user, token = await auth_service.register(
        db, data.phone, data.password, data.code, data.nickname,
        data.consent_recording, data.consent_resume_process, _client_ip(request),
    )
    quota = await get_quota(db, user.id)
    return TokenOut(token=token, user=UserOut(**auth_service.build_user_out(user, quota)))


@router.post("/login", response_model=TokenOut)
async def login(data: LoginIn, db: AsyncSession = Depends(get_db), request: Request = None):
    """登录"""
    user, token = await auth_service.login(db, data.phone, data.password, _client_ip(request))
    quota = await get_quota(db, user.id)
    return TokenOut(token=token, user=UserOut(**auth_service.build_user_out(user, quota)))


@router.get("/me", response_model=TokenOut)
async def me(user: Annotated[User, Depends(current_user)],
            db: AsyncSession = Depends(get_db)):
    """获取当前用户"""
    quota = await get_quota(db, user.id)
    token = create_access_token({"user_id": user.id, "role": user.role})
    return TokenOut(token=token, user=UserOut(**auth_service.build_user_out(user, quota)))


@router.post("/admin/login", response_model=AdminTokenOut)
async def admin_login(data: AdminLoginIn, db: AsyncSession = Depends(get_db),
                      request: Request = None):
    """管理员登录"""
    from sqlalchemy import select
    admin = (await db.execute(
        select(AdminUser).where(AdminUser.username == data.username)
    )).scalar_one_or_none()
    if not admin or not verify_password(data.password, admin.password_hash or ""):
        from ..exceptions import err_unauthorized
        raise err_unauthorized("管理员账号或密码错误")
    if admin.status != 1:
        from ..exceptions import err_forbidden
        raise err_forbidden("管理员账号已停用")
    admin.last_login_at = datetime.now()
    admin.last_login_ip = _client_ip(request)
    await db.commit()
    token = create_access_token({"admin_id": admin.id, "role": admin.role})
    return AdminTokenOut(
        token=token, admin_id=admin.id, username=admin.username,
        real_name=admin.real_name, role=admin.role,
    )
