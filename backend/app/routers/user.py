"""用户路由：资料/额度/消息"""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..models.system import UserMessage
from ..services import auth_service
from ..services.quota_service import get_quota, quota_out
from ..services.compliance_service import get_consents

router = APIRouter()


@router.get("/profile")
async def get_profile(user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db)):
    """获取个人资料"""
    quota = await get_quota(db, user.id)
    consents = await get_consents(db, user.id)
    return ok({**auth_service.build_user_out(user, quota), "consents": consents})


@router.put("/profile")
async def update_profile(payload: dict, user: Annotated[User, Depends(current_user)],
                         db: AsyncSession = Depends(get_db)):
    """更新个人资料"""
    for k in ("nickname", "avatar_url", "job_status", "target_industry", "birth_year"):
        v = payload.get(k)
        if v is not None:
            setattr(user, k, v)
    await db.commit()
    quota = await get_quota(db, user.id)
    return ok(auth_service.build_user_out(user, quota))


@router.get("/quota")
async def get_quota_api(user: Annotated[User, Depends(current_user)],
                        db: AsyncSession = Depends(get_db)):
    """获取额度"""
    q = await get_quota(db, user.id)
    return ok(quota_out(q))


@router.get("/messages")
async def list_messages(user: Annotated[User, Depends(current_user)],
                        db: AsyncSession = Depends(get_db),
                        page: int = 1, page_size: int = 20):
    """消息列表"""
    total = (await db.execute(
        select(func.count(UserMessage.id)).where(UserMessage.user_id == user.id)
    )).scalar()
    rows = (await db.execute(
        select(UserMessage).where(UserMessage.user_id == user.id)
        .order_by(UserMessage.created_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )).scalars().all()
    return ok({
        "total": total, "page": page, "page_size": page_size,
        "list": [{"id": m.id, "msg_type": m.msg_type, "title": m.title,
                  "content": m.content, "biz_type": m.biz_type, "biz_id": m.biz_id,
                  "is_read": bool(m.is_read), "created_at": m.created_at.isoformat()} for m in rows],
    })


@router.post("/messages/{msg_id}/read")
async def read_message(msg_id: int, user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db)):
    """标记已读"""
    m = await db.get(UserMessage, msg_id)
    if m and m.user_id == user.id:
        m.is_read = 1
        m.read_at = datetime.now()
        await db.commit()
    return ok({"id": msg_id, "is_read": True})


@router.get("/messages/unread-count")
async def unread_count(user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db)):
    """未读消息数"""
    cnt = (await db.execute(
        select(func.count(UserMessage.id)).where(
            UserMessage.user_id == user.id, UserMessage.is_read == 0
        )
    )).scalar()
    return ok({"count": cnt})
