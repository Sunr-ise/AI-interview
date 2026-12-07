from __future__ import annotations
from typing import Optional
"""提示词加载器：从 prompt_config 表按 status=1 取最新上线版本"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.system import PromptConfig


async def load_prompt(db: AsyncSession, prompt_key: str) -> Optional[str]:
    """加载指定 key 的已上线提示词内容。Mock 模式下不实际使用，但行为保留。"""
    stmt = (
        select(PromptConfig)
        .where(PromptConfig.prompt_key == prompt_key, PromptConfig.status == 1)
        .order_by(PromptConfig.id.desc())
        .limit(1)
    )
    result = await db.execute(stmt)
    row = result.scalar_one_or_none()
    return row.content if row else None
