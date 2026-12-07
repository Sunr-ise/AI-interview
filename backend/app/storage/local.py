"""本地文件存储"""
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import aiofiles

from ..config import settings


async def save_file(data: bytes, subdir: str, ext: str) -> tuple[str, str, datetime]:
    """保存文件到本地，返回 (file_url, relative_path, expire_at)。"""
    filename = f"{uuid.uuid4().hex}.{ext}"
    base = settings.storage_path / subdir
    base.mkdir(parents=True, exist_ok=True)
    path = base / filename
    async with aiofiles.open(path, "wb") as f:
        await f.write(data)
    url = f"{settings.STATIC_URL_PREFIX}/{subdir}/{filename}"
    # 音频 90 天过期，其他长期
    expire = datetime.now() + timedelta(days=90) if subdir == "audio" else datetime(2099, 1, 1)
    return url, str(path), expire


async def save_resume_file(data: bytes, ext: str) -> tuple[str, str]:
    url, path, _ = await save_file(data, "resume", ext)
    return url, path


async def save_audio_file(data: bytes, ext: str = "opus") -> tuple[str, str, datetime]:
    return await save_file(data, "audio", ext)


async def save_pdf_file(data: bytes) -> tuple[str, str, datetime]:
    url, path, expire = await save_file(data, "pdf", "pdf")
    # PDF 7 天下载有效期
    expire = datetime.now() + timedelta(days=7)
    return url, path, expire
