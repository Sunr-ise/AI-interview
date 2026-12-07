"""额度服务"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..exceptions import err_payment
from ..models.membership import UsageQuota, UserSubscription


async def get_quota(db: AsyncSession, user_id: int) -> UsageQuota:
    q = (await db.execute(
        select(UsageQuota).where(UsageQuota.user_id == user_id)
    )).scalar_one_or_none()
    if not q:
        # 初始化
        q = UsageQuota(user_id=user_id, free_total=3, free_used=0, is_vip=0)
        db.add(q)
        await db.flush()
        # 检查是否有生效中订阅
        sub = (await db.execute(
            select(UserSubscription)
            .where(UserSubscription.user_id == user_id,
                   UserSubscription.status == 1,
                   UserSubscription.expire_at > datetime.now())
            .order_by(UserSubscription.expire_at.desc())
            .limit(1)
        )).scalar_one_or_none()
        if sub:
            q.is_vip = 1
            q.vip_expire_at = sub.expire_at
    return q


async def check_and_deduct(db: AsyncSession, user_id: int) -> UsageQuota:
    """发起面试前校验并扣减额度。会员不扣，免费扣 free_used。"""
    q = await get_quota(db, user_id)
    # 同步会员状态
    sub = (await db.execute(
        select(UserSubscription)
        .where(UserSubscription.user_id == user_id,
               UserSubscription.status == 1,
               UserSubscription.expire_at > datetime.now())
        .order_by(UserSubscription.expire_at.desc())
        .limit(1)
    )).scalar_one_or_none()
    if sub:
        q.is_vip = 1
        q.vip_expire_at = sub.expire_at
    else:
        q.is_vip = 0
        q.vip_expire_at = None
    if q.is_vip:
        q.vip_monthly_used += 1
    else:
        if q.free_used >= q.free_total:
            raise err_payment("免费额度已用尽，请订阅会员解锁不限次面试")
        q.free_used += 1
    return q


async def refund(db: AsyncSession, user_id: int):
    """报告生成失败退还额度"""
    q = await get_quota(db, user_id)
    if q.is_vip:
        q.vip_monthly_used = max(0, q.vip_monthly_used - 1)
    else:
        q.free_used = max(0, q.free_used - 1)


def quota_out(q: UsageQuota) -> dict:
    return {
        "user_id": q.user_id,
        "is_vip": bool(q.is_vip),
        "free_total": q.free_total,
        "free_used": q.free_used,
        "remaining": max(0, q.free_total - q.free_used) if not q.is_vip else 999,
        "vip_expire_at": q.vip_expire_at.isoformat() if q.vip_expire_at else None,
    }
