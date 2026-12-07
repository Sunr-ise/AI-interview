from __future__ import annotations
from typing import Optional
"""认证服务：注册/登录/验证码/JWT"""
from datetime import datetime, timedelta
from ipaddress import ip_address

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..exceptions import err_bad_request, err_conflict
from ..models.user import User, SmsVerifyCode, UserConsent
from ..models.membership import UsageQuota
from ..security import (
    aes_encrypt, create_access_token, hash_password, phone_hash,
    verify_password,
)


# 简单内存限频（生产用 Redis）
_sms_rate: dict[str, datetime] = {}


def _check_sms_rate(phone_h: str):
    last = _sms_rate.get(phone_h)
    now = datetime.now()
    if last and (now - last).total_seconds() < 60:
        raise err_bad_request("验证码请求过于频繁，请60秒后重试")
    _sms_rate[phone_h] = now


async def send_code(db: AsyncSession, phone: str, biz_type: str, ip: Optional[str] = None):
    """发送验证码。dev 模式不实际发送，固定 1234，返回固定码供前端调试。"""
    ph = phone_hash(phone)
    _check_sms_rate(ph)
    # dev 模式：直接返回固定码
    code = settings.DEV_SMS_CODE
    # 落库（即使 dev 也走流程，便于切真实）
    record = SmsVerifyCode(
        phone_hash=ph, biz_type=biz_type,
        code_hash=hash_password(code), ip=ip,
        expire_at=datetime.now() + timedelta(minutes=5),
    )
    db.add(record)
    await db.commit()
    return {"sent": True, "dev_code": code if settings.SMS_PROVIDER == "dev" else None}


async def _verify_code(db: AsyncSession, phone: str, code: str, biz_type: str) -> bool:
    """校验验证码。dev 模式固定 1234。"""
    if settings.SMS_PROVIDER == "dev" and code == settings.DEV_SMS_CODE:
        return True
    ph = phone_hash(phone)
    stmt = (
        select(SmsVerifyCode)
        .where(
            SmsVerifyCode.phone_hash == ph,
            SmsVerifyCode.biz_type == biz_type,
            SmsVerifyCode.used == 0,
            SmsVerifyCode.expire_at > datetime.now(),
        )
        .order_by(SmsVerifyCode.id.desc())
        .limit(1)
    )
    record = (await db.execute(stmt)).scalar_one_or_none()
    if not record:
        raise err_bad_request("验证码无效或已过期")
    if not verify_password(code, record.code_hash):
        raise err_bad_request("验证码错误")
    record.used = 1
    return True


async def register(db: AsyncSession, phone: str, password: str, code: str,
                   nickname: Optional[str], consent_recording: bool,
                   consent_resume_process: bool, ip: Optional[str] = None) -> tuple[User, str]:
    """注册：校验验证码 → 建用户 → 初始化额度 → 写授权 → 签 JWT"""
    await _verify_code(db, phone, code, "register")
    ph = phone_hash(phone)
    # 唯一性
    exist = await db.execute(select(User).where(User.phone_hash == ph, User.deleted_at.is_(None)))
    if exist.scalar_one_or_none():
        raise err_conflict("该手机号已注册")
    user = User(
        phone=aes_encrypt(phone), phone_hash=ph,
        password_hash=hash_password(password),
        nickname=nickname or f"用户{phone[-4:]}",
        role="free", status=1, register_channel="phone",
    )
    db.add(user)
    await db.flush()
    # 额度
    db.add(UsageQuota(user_id=user.id, free_total=3, free_used=0, is_vip=0))
    # 授权
    if consent_recording:
        db.add(UserConsent(user_id=user.id, consent_type="recording", granted=1,
                           policy_ver="v1.0", grant_ip=ip))
    if consent_resume_process:
        db.add(UserConsent(user_id=user.id, consent_type="resume_process", granted=1,
                           policy_ver="v1.0", grant_ip=ip))
    db.add(UserConsent(user_id=user.id, consent_type="auth_privacy", granted=1,
                       policy_ver="v1.0", grant_ip=ip))
    await db.commit()
    token = create_access_token({"user_id": user.id, "role": user.role})
    return user, token


async def login(db: AsyncSession, phone: str, password: str, ip: Optional[str] = None) -> tuple[User, str]:
    """登录：手机号+密码"""
    ph = phone_hash(phone)
    user = (await db.execute(
        select(User).where(User.phone_hash == ph, User.deleted_at.is_(None))
    )).scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash or ""):
        raise err_bad_request("手机号或密码错误")
    if user.status == 2:
        raise err_bad_request("账号已被封禁")
    user.last_login_at = datetime.now()
    user.last_login_ip = ip
    await db.commit()
    token = create_access_token({"user_id": user.id, "role": user.role})
    return user, token


def build_user_out(user: User, quota: Optional[UsageQuota] = None) -> dict:
    is_vip = bool(quota and quota.is_vip) or user.role == "vip"
    return {
        "id": user.id,
        "nickname": user.nickname,
        "avatar_url": user.avatar_url or "",
        "role": user.role,
        "job_status": user.job_status,
        "target_industry": user.target_industry,
        "is_vip": is_vip,
        "vip_expire_at": quota.vip_expire_at.isoformat() if (quota and quota.vip_expire_at) else None,
    }
