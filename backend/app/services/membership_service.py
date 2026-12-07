from __future__ import annotations
from typing import Optional
"""会员与订单服务"""
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..exceptions import err_bad_request, err_not_found
from ..models.membership import (
    MembershipPlan, UserSubscription, UsageQuota, OrderInfo, PaymentRecord,
)
from ..models.user import User
from ..security import gen_order_no
from .quota_service import get_quota


async def list_plans(db: AsyncSession) -> list[dict]:
    rows = (await db.execute(
        select(MembershipPlan).where(MembershipPlan.on_sale == 1)
        .order_by(MembershipPlan.sort_no.desc())
    )).scalars().all()
    return [{"id": p.id, "plan_code": p.plan_code, "plan_name": p.plan_name,
             "duration_days": p.duration_days, "price": float(p.price),
             "origin_price": float(p.origin_price) if p.origin_price else None,
             "discount_note": p.discount_note, "sort_no": p.sort_no,
             "on_sale": bool(p.on_sale)} for p in rows]


async def create_order(db: AsyncSession, user_id: int, plan_id: int,
                       pay_channel: str, client_ip: Optional[str] = None) -> dict:
    plan = await db.get(MembershipPlan, plan_id)
    if not plan or not plan.on_sale:
        raise err_not_found("套餐不存在或已下架")
    order = OrderInfo(
        order_no=gen_order_no(), user_id=user_id, plan_id=plan_id,
        order_type="subscribe", amount=plan.price, pay_amount=plan.price,
        pay_channel=pay_channel, status=1,
        expire_at=datetime.now() + timedelta(minutes=30),
        client_ip=client_ip,
    )
    db.add(order)
    await db.commit()
    return {"order_id": order.id, "order_no": order.order_no,
            "amount": float(order.amount), "pay_channel": pay_channel,
            "expire_at": order.expire_at.isoformat()}


async def pay_callback(db: AsyncSession, order_no: str, transaction_no: str,
                       pay_channel: str) -> dict:
    """支付回调（模拟支付成功）"""
    order = (await db.execute(
        select(OrderInfo).where(OrderInfo.order_no == order_no)
    )).scalar_one_or_none()
    if not order:
        raise err_not_found("订单不存在")
    if order.status == 2:
        return {"paid": True, "message": "已支付"}
    plan = await db.get(MembershipPlan, order.plan_id)
    # 更新订单
    order.status = 2
    order.paid_at = datetime.now()
    # 写支付流水
    db.add(PaymentRecord(
        order_id=order.id, order_no=order.order_no,
        transaction_no=transaction_no, pay_channel=pay_channel,
        amount=order.pay_amount, notify_status=1, notified_at=datetime.now(),
    ))
    # 生效订阅
    now = datetime.now()
    # 现有订阅是否在生效中（叠加续期）
    existing = (await db.execute(
        select(UserSubscription).where(
            UserSubscription.user_id == order.user_id,
            UserSubscription.status == 1,
            UserSubscription.expire_at > now,
        ).order_by(UserSubscription.expire_at.desc()).limit(1)
    )).scalar_one_or_none()
    start = now
    if existing and existing.expire_at > now:
        start = existing.expire_at
    expire = start + timedelta(days=plan.duration_days)
    sub = UserSubscription(
        user_id=order.user_id, plan_id=order.plan_id, order_id=order.id,
        start_at=start, expire_at=expire, status=1,
    )
    db.add(sub)
    # 更新额度缓存
    q = await get_quota(db, order.user_id)
    q.is_vip = 1
    q.vip_expire_at = expire
    # 用户角色
    user = await db.get(User, order.user_id)
    if user:
        user.role = "vip"
    await db.commit()
    return {"paid": True, "expire_at": expire.isoformat()}


async def list_orders(db: AsyncSession, user_id: int) -> list[dict]:
    rows = (await db.execute(
        select(OrderInfo).where(OrderInfo.user_id == user_id)
        .order_by(OrderInfo.created_at.desc())
    )).scalars().all()
    return [{"id": o.id, "order_no": o.order_no, "plan_id": o.plan_id,
             "order_type": o.order_type, "amount": float(o.amount),
             "pay_amount": float(o.pay_amount), "pay_channel": o.pay_channel,
             "status": o.status, "paid_at": o.paid_at.isoformat() if o.paid_at else None,
             "created_at": o.created_at.isoformat() if o.created_at else None} for o in rows]


async def get_subscription(db: AsyncSession, user_id: int) -> dict:
    sub = (await db.execute(
        select(UserSubscription).where(
            UserSubscription.user_id == user_id,
            UserSubscription.status == 1,
        ).order_by(UserSubscription.expire_at.desc()).limit(1)
    )).scalar_one_or_none()
    if not sub:
        return {"has_subscription": False}
    return {
        "has_subscription": True,
        "plan_id": sub.plan_id, "start_at": sub.start_at.isoformat(),
        "expire_at": sub.expire_at.isoformat(),
        "is_active": sub.expire_at > datetime.now(),
    }
