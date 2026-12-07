from __future__ import annotations
"""合规路由：授权/删除申请/审计"""
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..services import compliance_service

router = APIRouter()


def _client_ip(request: Request) -> Optional[str]:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else None


@router.get("/consents")
async def get_consents(user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db)):
    """我的授权"""
    return ok(await compliance_service.get_consents(db, user.id))


@router.put("/consents/{consent_type}")
async def update_consent(consent_type: str, payload: dict,
                          user: Annotated[User, Depends(current_user)],
                          db: AsyncSession = Depends(get_db), request: Request = None):
    """更新授权（grant: true/false）"""
    granted = bool(payload.get("granted", False))
    await compliance_service.update_consent(db, user.id, consent_type, granted, _client_ip(request))
    return ok({"consent_type": consent_type, "granted": granted})


@router.post("/deletion")
async def request_deletion(payload: dict, user: Annotated[User, Depends(current_user)],
                            db: AsyncSession = Depends(get_db)):
    """申请删除数据（7 天宽限期）"""
    target_type = payload.get("target_type", "all")
    target_id = payload.get("target_id")
    return ok(await compliance_service.request_deletion(db, user.id, target_type, target_id))


@router.post("/deletion/{task_id}/cancel")
async def cancel_deletion(task_id: int, user: Annotated[User, Depends(current_user)],
                           db: AsyncSession = Depends(get_db)):
    """取消删除申请"""
    await compliance_service.cancel_deletion(db, task_id, user.id)
    return ok({"task_id": task_id, "status": "cancelled"})
