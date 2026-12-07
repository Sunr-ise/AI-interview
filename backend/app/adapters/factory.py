"""适配层工厂：按 config.AI_PROVIDER 选择实现"""
from functools import lru_cache

from ..config import settings
from .llm.mock import MockLLM
from .asr.mock import MockASR
from .tts.mock import MockTTS


@lru_cache
def get_llm():
    provider = settings.AI_PROVIDER
    if provider == "openai":
        try:
            from .llm.openai import OpenAILLM  # noqa
            return OpenAILLM()
        except Exception:
            pass  # 降级到 mock
    return MockLLM()


@lru_cache
def get_asr():
    return MockASR()


@lru_cache
def get_tts():
    return MockTTS()
