"""成长档案路由：能力快照/历史/统计/趋势"""
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..schemas.growth import SnapshotOut, SessionHistoryOut, GrowthStatOut
from ..services import growth_service

router = APIRouter()


@router.get("/snapshots", response_model=list[SnapshotOut])
async def list_snapshots(user: Annotated[User, Depends(current_user)],
                         db: AsyncSession = Depends(get_db),
                         limit: int = Query(100, ge=1, le=500)):
    """能力快照列表（用于雷达图/趋势图）"""
    return await growth_service.list_snapshots(db, user.id, limit)


@router.get("/history", response_model=list[SessionHistoryOut])
async def list_history(user: Annotated[User, Depends(current_user)],
                       db: AsyncSession = Depends(get_db),
                       limit: int = Query(100, ge=1, le=500)):
    """历史面试场次"""
    return await growth_service.list_history(db, user.id, limit)


@router.get("/stats", response_model=GrowthStatOut)
async def get_stats(user: Annotated[User, Depends(current_user)],
                    db: AsyncSession = Depends(get_db)):
    """成长统计（次数/平均分/提升）"""
    return await growth_service.get_stats(db, user.id)
