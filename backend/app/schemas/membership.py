from __future__ import annotations
from typing import Optional
"""会员与订单 Schema"""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class PlanOut(BaseModel):
    id: int
    plan_code: str
    plan_name: str
    duration_days: int
    price: Decimal
    origin_price: Optional[Decimal] = None
    discount_note: Optional[str] = None
    sort_no: int = 0
    on_sale: bool = True


class QuotaOut(BaseModel):
    user_id: int
    is_vip: bool = False
    free_total: int = 3
    free_used: int = 0
    remaining: int = 0
    vip_expire_at: Optional[datetime] = None


class OrderOut(BaseModel):
    id: int
    order_no: str
    plan_id: int
    order_type: str = "subscribe"
    amount: Decimal
    pay_amount: Decimal
    pay_channel: Optional[str] = None
    status: int = 1
    paid_at: Optional[datetime] = None
    created_at: Optional[datetime] = None


class SubscribeIn(BaseModel):
    plan_id: int
    pay_channel: str = "wechat"


class PayCallbackIn(BaseModel):
    order_no: str
    transaction_no: str
    pay_channel: str
