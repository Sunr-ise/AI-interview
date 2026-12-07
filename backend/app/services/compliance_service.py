from __future__ import annotations
from typing import Optional
"""合规服务：授权/删除/审计"""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.user import UserConsent
from ..models.system import DataDeletionTask, AuditLog


async def get_consents(db: AsyncSession, user_id: int) -> list[dict]:
    rows = (await db.execute(
        select(UserConsent).where(UserConsent.user_id == user_id)
    )).scalars().all()
    return [{"consent_type": c.consent_type, "granted": bool(c.granted),
             "policy_ver": c.policy_ver,
             "grant_at": c.grant_at.isoformat() if c.grant_at else None,
             "revoke_at": c.revoke_at.isoformat() if c.revoke_at else None} for c in rows]


async def update_consent(db: AsyncSession, user_id: int, consent_type: str,
                          granted: bool, ip: Optional[str] = None):
    c = (await db.execute(
        select(UserConsent).where(UserConsent.user_id == user_id,
                                   UserConsent.consent_type == consent_type)
    )).scalar_one_or_none()
    if c:
        c.granted = 1 if granted else 0
        if not granted:
            c.revoke_at = datetime.now()
    else:
        c = UserConsent(user_id=user_id, consent_type=consent_type,
                        granted=1 if granted else 0, policy_ver="v1.0",
                        grant_ip=ip, grant_at=datetime.now())
        db.add(c)
    await db.commit()


async def request_deletion(db: AsyncSession, user_id: int, target_type: str,
                            target_id: Optional[int] = None) -> dict:
    """申请删除（7 天宽限期）"""
    task = DataDeletionTask(
        user_id=user_id, target_type=target_type, target_id=target_id,
        status=1, execute_at=datetime.now() + timedelta(days=7),
    )
    db.add(task)
    await db.commit()
    return {"task_id": task.id, "execute_at": task.execute_at.isoformat(),
            "grace_days": 7}


async def cancel_deletion(db: AsyncSession, task_id: int, user_id: int):
    t = await db.get(DataDeletionTask, task_id)
    if t and t.user_id == user_id and t.status == 1:
        t.status = 4  # 取消
        await db.commit()


async def write_audit(db: AsyncSession, operator_type: str, operator_id: Optional[int],
                      action: str, target_type: Optional[str] = None,
                      target_id: Optional[int] = None, detail: Optional[str] = None,
                      ip: Optional[str] = None, ua: Optional[str] = None):
    db.add(AuditLog(
        operator_type=operator_type, operator_id=operator_id,
        action=action, target_type=target_type, target_id=target_id,
        detail=detail, ip=ip, user_agent=ua,
    ))
