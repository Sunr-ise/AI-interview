from __future__ import annotations
"""管理后台路由：用户/订单/内容/系统配置管理"""
from datetime import datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_admin
from ..exceptions import ok
from ..models.system import AdminUser, PromptConfig, SysDict, SysDictItem
from ..models.user import User
from ..models.membership import MembershipPlan, OrderInfo, UserSubscription, UsageQuota
from ..models.report import EvaluationReport, EvalDimension
from ..models.interview import InterviewSession, InterviewPersona, TtsVoice
from ..models.content import QuestionBank, ExperiencePost, KnowledgeArticle
from ..models.growth import ExportTask
from ..security import hash_password

router = APIRouter()


def _client_ip(request: Request) -> Optional[str]:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else None


# ---------- 用户管理 ----------
@router.get("/users")
async def list_users(admin: Annotated[AdminUser, Depends(current_admin)],
                     db: AsyncSession = Depends(get_db),
                     keyword: str = Query(None),
                     role: str = Query(None),
                     status: int = Query(None),
                     page: int = Query(1, ge=1),
                     page_size: int = Query(20, ge=1, le=100)):
    """用户列表"""
    stmt = select(User).where(User.deleted_at.is_(None))
    if keyword:
        stmt = stmt.where(User.nickname.like(f"%{keyword}%"))
    if role:
        stmt = stmt.where(User.role == role)
    if status is not None:
        stmt = stmt.where(User.status == status)
    total = (await db.execute(
        select(func.count()).select_from(stmt.subquery())
    )).scalar()
    rows = (await db.execute(
        stmt.order_by(User.created_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )).scalars().all()
    return ok({
        "total": total, "page": page, "page_size": page_size,
        "list": [{"id": u.id, "nickname": u.nickname, "phone": "***", "role": u.role,
                  "status": u.status, "job_status": u.job_status,
                  "register_channel": u.register_channel,
                  "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
                  "created_at": u.created_at.isoformat() if u.created_at else None}
                 for u in rows],
    })


@router.put("/users/{user_id}/status")
async def update_user_status(user_id: int, payload: dict,
                              admin: Annotated[AdminUser, Depends(current_admin)],
                              db: AsyncSession = Depends(get_db)):
    """更新用户状态（1正常/2封禁）"""
    user = await db.get(User, user_id)
    if not user:
        from ..exceptions import err_not_found
        raise err_not_found("用户不存在")
    user.status = int(payload.get("status", 1))
    await db.commit()
    return ok({"id": user_id, "status": user.status})


# ---------- 套餐/订单管理 ----------
@router.post("/plans")
async def create_plan(payload: dict, admin: Annotated[AdminUser, Depends(current_admin)],
                       db: AsyncSession = Depends(get_db)):
    """创建会员套餐"""
    plan = MembershipPlan(
        plan_code=payload["plan_code"], plan_name=payload["plan_name"],
        duration_days=int(payload["duration_days"]),
        price=payload["price"], origin_price=payload.get("origin_price"),
        discount_note=payload.get("discount_note"),
        sort_no=int(payload.get("sort_no", 0)),
        on_sale=int(payload.get("on_sale", 1)),
    )
    db.add(plan)
    await db.commit()
    return ok({"id": plan.id, "plan_code": plan.plan_code})


@router.get("/orders")
async def list_all_orders(admin: Annotated[AdminUser, Depends(current_admin)],
                          db: AsyncSession = Depends(get_db),
                          status: int = Query(None),
                          page: int = Query(1, ge=1),
                          page_size: int = Query(20, ge=1, le=100)):
    """所有订单"""
    stmt = select(OrderInfo)
    if status is not None:
        stmt = stmt.where(OrderInfo.status == status)
    total = (await db.execute(
        select(func.count()).select_from(stmt.subquery())
    )).scalar()
    rows = (await db.execute(
        stmt.order_by(OrderInfo.created_at.desc())
        .offset((page - 1) * page_size).limit(page_size)
    )).scalars().all()
    return ok({
        "total": total, "page": page, "page_size": page_size,
        "list": [{"id": o.id, "order_no": o.order_no, "user_id": o.user_id,
                  "plan_id": o.plan_id, "amount": float(o.amount),
                  "status": o.status, "pay_channel": o.pay_channel,
                  "paid_at": o.paid_at.isoformat() if o.paid_at else None,
                  "created_at": o.created_at.isoformat() if o.created_at else None}
                 for o in rows],
    })


# ---------- 题库管理 ----------
@router.post("/questions")
async def create_question(payload: dict, admin: Annotated[AdminUser, Depends(current_admin)],
                            db: AsyncSession = Depends(get_db)):
    """新增题库题目"""
    q = QuestionBank(
        job_title=payload.get("job_title", "通用"),
        industry=payload.get("industry"),
        stage=payload["stage"], question_type=payload.get("question_type", "open"),
        difficulty=payload.get("difficulty", "junior"),
        content=payload["content"], exam_point=payload.get("exam_point"),
        answer_hint=payload.get("answer_hint"),
        tags=payload.get("tags"), hot_score=int(payload.get("hot_score", 0)),
        status=1,
    )
    db.add(q)
    await db.commit()
    return ok({"id": q.id})


# ---------- 评分维度配置 ----------
@router.get("/dimensions")
async def list_dimensions(admin: Annotated[AdminUser, Depends(current_admin)],
                           db: AsyncSession = Depends(get_db)):
    """评分维度配置"""
    rows = (await db.execute(
        select(EvalDimension).order_by(EvalDimension.sort_no)
    )).scalars().all()
    return ok([{"id": d.id, "dimension_code": d.dimension_code,
                "dimension_name": d.dimension_name,
                "weight": float(d.weight), "description": d.description,
                "score_source": d.score_source, "sort_no": d.sort_no,
                "enabled": bool(d.enabled)} for d in rows])


@router.put("/dimensions/{dim_id}")
async def update_dimension(dim_id: int, payload: dict,
                            admin: Annotated[AdminUser, Depends(current_admin)],
                            db: AsyncSession = Depends(get_db)):
    """更新评分维度"""
    d = await db.get(EvalDimension, dim_id)
    if not d:
        from ..exceptions import err_not_found
        raise err_not_found("维度不存在")
    for k in ("dimension_name", "weight", "description", "score_source", "sort_no"):
        v = payload.get(k)
        if v is not None:
            setattr(d, k, v)
    if "enabled" in payload:
        d.enabled = int(payload["enabled"])
    await db.commit()
    return ok({"id": dim_id})


# ---------- 人设/音色管理 ----------
@router.get("/personas")
async def list_personas_admin(admin: Annotated[AdminUser, Depends(current_admin)],
                               db: AsyncSession = Depends(get_db)):
    """人设列表（含已禁用）"""
    rows = (await db.execute(
        select(InterviewPersona).order_by(InterviewPersona.sort_no)
    )).scalars().all()
    return ok([{"id": p.id, "persona_code": p.persona_code,
                "persona_name": p.persona_name, "description": p.description,
                "is_vip_only": bool(p.is_vip_only), "sort_no": p.sort_no,
                "enabled": bool(p.enabled)} for p in rows])


@router.get("/voices")
async def list_voices_admin(admin: Annotated[AdminUser, Depends(current_admin)],
                              db: AsyncSession = Depends(get_db)):
    """音色列表"""
    rows = (await db.execute(
        select(TtsVoice).order_by(TtsVoice.sort_no)
    )).scalars().all()
    return ok([{"id": v.id, "voice_code": v.voice_code, "voice_name": v.voice_name,
                "gender": v.gender, "vendor": v.vendor, "vendor_voice_id": v.vendor_voice_id,
                "sample_url": v.sample_url, "is_vip_only": bool(v.is_vip_only),
                "sort_no": v.sort_no, "enabled": bool(v.enabled)} for v in rows])


# ---------- Prompt 配置 ----------
@router.get("/prompts")
async def list_prompts(admin: Annotated[AdminUser, Depends(current_admin)],
                        db: AsyncSession = Depends(get_db)):
    """Prompt 配置列表"""
    rows = (await db.execute(
        select(PromptConfig).order_by(PromptConfig.created_at.desc())
    )).scalars().all()
    return ok([{"id": p.id, "prompt_key": p.prompt_key, "version": p.version,
                "title": p.title, "gray_ratio": p.gray_ratio, "status": p.status,
                "remark": p.remark, "created_at": p.created_at.isoformat()}
               for p in rows])


@router.put("/prompts/{prompt_id}/status")
async def update_prompt_status(prompt_id: int, payload: dict,
                                admin: Annotated[AdminUser, Depends(current_admin)],
                                db: AsyncSession = Depends(get_db)):
    """更新 Prompt 启用状态（灰度）"""
    p = await db.get(PromptConfig, prompt_id)
    if not p:
        from ..exceptions import err_not_found
        raise err_not_found("Prompt 不存在")
    p.status = int(payload.get("status", 0))
    if "gray_ratio" in payload:
        p.gray_ratio = int(payload["gray_ratio"])
    await db.commit()
    return ok({"id": prompt_id, "status": p.status, "gray_ratio": p.gray_ratio})


# ---------- 报表统计 ----------
@router.get("/stats/overview")
async def stats_overview(admin: Annotated[AdminUser, Depends(current_admin)],
                          db: AsyncSession = Depends(get_db)):
    """概览统计"""
    user_cnt = (await db.execute(select(func.count(User.id)).where(User.deleted_at.is_(None)))).scalar()
    order_cnt = (await db.execute(select(func.count(OrderInfo.id)))).scalar()
    paid_amt = (await db.execute(
        select(func.coalesce(func.sum(OrderInfo.pay_amount), 0))
        .where(OrderInfo.status == 2)
    )).scalar()
    session_cnt = (await db.execute(select(func.count(InterviewSession.id)))).scalar()
    report_cnt = (await db.execute(
        select(func.count(EvaluationReport.id)).where(EvaluationReport.deleted_at.is_(None))
    )).scalar()
    return ok({
        "user_count": user_cnt, "order_count": order_cnt,
        "paid_amount": float(paid_amt or 0),
        "session_count": session_cnt, "report_count": report_cnt,
    })
