from __future__ import annotations
"""公共依赖：当前用户 / 管理员 / 授权校验 / 额度校验"""
from typing import Annotated, Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .database import get_db
from .exceptions import err_forbidden, err_unauthorized
from .models.user import User
from .models.system import AdminUser
from .security import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


async def current_user(
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if creds is None:
        raise err_unauthorized()
    try:
        payload = decode_token(creds.credentials)
    except Exception:
        raise err_unauthorized("登录已过期，请重新登录")
    user_id = payload.get("user_id")
    if not user_id:
        raise err_unauthorized()
    user = await db.get(User, int(user_id))
    if not user or user.status != 1:
        raise err_unauthorized("账号不可用")
    if user.deleted_at is not None:
        raise err_unauthorized("账号已注销")
    return user


async def current_admin(
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AdminUser:
    if creds is None:
        raise err_unauthorized()
    try:
        payload = decode_token(creds.credentials)
    except Exception:
        raise err_unauthorized()
    admin_id = payload.get("admin_id")
    if not admin_id:
        raise err_forbidden("非管理员")
    admin = await db.get(AdminUser, int(admin_id))
    if not admin or admin.status != 1:
        raise err_forbidden("管理员账号不可用")
    return admin


async def optional_user(
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Optional[User]:
    if creds is None:
        return None
    try:
        payload = decode_token(creds.credentials)
    except Exception:
        return None
    user_id = payload.get("user_id")
    if not user_id:
        return None
    user = await db.get(User, int(user_id))
    if not user or user.status != 1 or user.deleted_at is not None:
        return None
    return user
