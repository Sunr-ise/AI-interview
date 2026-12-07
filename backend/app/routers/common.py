"""公共接口：字典/配置/文件上传"""
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..exceptions import ok
from ..models.system import SysDict, SysDictItem
from ..adapters.factory import get_tts
from sqlalchemy import select

router = APIRouter()


@router.get("/dict/{code}")
async def get_dict(code: str, db: AsyncSession = Depends(get_db)):
    """获取字典项"""
    items = (await db.execute(
        select(SysDictItem).where(
            SysDictItem.dict_code == code, SysDictItem.enabled == 1
        ).order_by(SysDictItem.sort_no)
    )).scalars().all()
    return ok([{"item_value": i.item_value, "item_label": i.item_label} for i in items])


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """通用文件上传"""
    from ..storage.local import save_file
    content = await file.read()
    ext = (file.filename or "file").rsplit(".", 1)[-1].lower()
    url, _, _ = await save_file(content, "common", ext)
    return ok({"url": url, "filename": file.filename, "size": len(content)})


@router.post("/tts")
async def tts_synthesize(payload: dict):
    """文本转语音（Mock：返回占位，前端用浏览器 Web Speech API 朗读）"""
    text = payload.get("text", "")
    voice_code = payload.get("voice_code", "female_warm")
    tts = get_tts()
    # 粗估时长：每字约 300ms
    duration_ms = max(len(text) * 300, 1000)
    return ok({
        "audio_url": "",  # Mock 不实际写文件
        "duration_ms": duration_ms,
        "size": 0,
        "fallback": "browser_speech_synthesis",
        "voice_code": voice_code,
    })
