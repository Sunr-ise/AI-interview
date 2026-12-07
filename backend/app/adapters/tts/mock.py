"""MockTTS：不合成音频，前端用浏览器 speechSynthesis 降级播放"""


class MockTTS:
    async def synthesize(self, text: str, voice_code: str = "female_warm") -> bytes:
        # MVP 返回空 bytes，前端用 Web Speech API 朗读
        return b""

    async def synthesize_stream(self, text: str, voice_code: str = "female_warm"):
        # 流式接口占位
        yield b""
