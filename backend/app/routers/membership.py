from __future__ import annotations
"""会员路由：套餐/订单/订阅/支付回调"""
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..schemas.membership import SubscribeIn, PayCallbackIn
from ..services import membership_service

router = APIRouter()


def _client_ip(request: Request) -> Optional[str]:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else None


@router.get("/plans")
async def list_plans(db: AsyncSession = Depends(get_db)):
    """套餐列表"""
    return ok(await membership_service.list_plans(db))


@router.post("/orders")
async def create_order(user: Annotated[User, Depends(current_user)],
                       data: SubscribeIn, db: AsyncSession = Depends(get_db),
                       request: Request = None):
    """创建订单"""
    return ok(await membership_service.create_order(
        db, user.id, data.plan_id, data.pay_channel, _client_ip(request)
    ))


@router.post("/pay/callback")
async def pay_callback(data: PayCallbackIn, db: AsyncSession = Depends(get_db)):
    """支付回调（Mock：直接模拟支付成功）"""
    import os, time
    transaction_no = data.transaction_no or f"PAY{time.strftime('%Y%m%d%H%M%S')}{os.urandom(3).hex()}"
    return ok(await membership_service.pay_callback(
        db, data.order_no, transaction_no, data.pay_channel
    ))


@router.get("/orders")
async def list_orders(user: Annotated[User, Depends(current_user)],
                      db: AsyncSession = Depends(get_db)):
    """我的订单"""
    return ok(await membership_service.list_orders(db, user.id))


@router.get("/subscription")
async def get_subscription(user: Annotated[User, Depends(current_user)],
                            db: AsyncSession = Depends(get_db)):
    """当前订阅"""
    return ok(await membership_service.get_subscription(db, user.id))
