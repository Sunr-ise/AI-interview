from __future__ import annotations
from typing import Optional
"""MockASR：直接返回前端已收集的文本（MVP 不做真实语音识别）"""


class MockASR:
    async def transcribe(self, audio_data: Optional[bytes], fallback_text: str = "") -> str:
        # MVP：前端用 textarea 收集文字作答，直接返回
        return fallback_text or ""
