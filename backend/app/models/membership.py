from __future__ import annotations
from typing import Optional
"""域 B：会员与订单"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, String, Integer, SmallInteger, Numeric, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class MembershipPlan(Base, TimestampMixin):
    __tablename__ = "membership_plan"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    plan_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    plan_name: Mapped[str] = mapped_column(String(50), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    origin_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), default=None)
    discount_note: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    sort_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    on_sale: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)


class UserSubscription(Base, TimestampMixin):
    __tablename__ = "user_subscription"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    plan_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    order_id: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)
    start_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    expire_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    auto_renew: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)


class UsageQuota(Base, TimestampMixin):
    __tablename__ = "usage_quota"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    free_total: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    free_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    vip_monthly_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stat_month: Mapped[str] = mapped_column(String(6), nullable=False, default="")
    vip_expire_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    is_vip: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)


class OrderInfo(Base, TimestampMixin):
    __tablename__ = "order_info"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    plan_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    order_type: Mapped[str] = mapped_column(String(20), nullable=False, default="subscribe")
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    pay_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    pay_channel: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    expire_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    refund_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    client_ip: Mapped[Optional[str]] = mapped_column(String(64), default=None)


class PaymentRecord(Base, TimestampMixin):
    __tablename__ = "payment_record"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    order_no: Mapped[str] = mapped_column(String(64), nullable=False)
    transaction_no: Mapped[Optional[str]] = mapped_column(String(128), default=None)
    pay_channel: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    notify_status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    notify_raw: Mapped[Optional[dict]] = mapped_column(JSON, default=None)
    notified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
