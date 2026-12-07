from __future__ import annotations
from typing import Optional
"""面试阶段流转规则（对应需求 2.2）"""
from ...schemas.common import STAGE_ORDER, STAGE_NAMES, STAGE_LIMITS


def next_stage(current: str) -> Optional[str]:
    """下一阶段编码，已是最后阶段返回 None"""
    idx = STAGE_ORDER.index(current) if current in STAGE_ORDER else -1
    if 0 <= idx < len(STAGE_ORDER) - 1:
        return STAGE_ORDER[idx + 1]
    return None


def stage_name(stage: str) -> str:
    return STAGE_NAMES.get(stage, stage)


def stage_min_max(stage: str) -> tuple[int, int]:
    return STAGE_LIMITS.get(stage, (1, 3))


def can_advance_stage(actual_count: int, stage: str, core_covered: bool) -> bool:
    """是否可进入下一阶段：达到下限且核心考察点已覆盖"""
    lo, _ = stage_min_max(stage)
    return actual_count >= lo and core_covered


def must_advance_stage(actual_count: int, stage: str) -> bool:
    """是否必须进入下一阶段：达到上限"""
    _, hi = stage_min_max(stage)
    return actual_count >= hi


# 30 分钟超时(毫秒)
MAX_DURATION_MS = 30 * 60 * 1000
# 单次作答最长 3 分钟
MAX_ANSWER_MS = 3 * 60 * 1000
