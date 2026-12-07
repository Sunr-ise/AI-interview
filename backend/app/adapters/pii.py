"""PII 脱敏管道：送入 LLM 前剥离直接标识"""
import re

PHONE_RE = re.compile(r"1[3-9]\d{9}")
ID_CARD_RE = re.compile(r"\d{17}[\dXx]")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# 地址关键词粗匹配
ADDR_RE = re.compile(r"(?:住址|地址|现居|家在)[:：\s]*([^\n，。,。]{4,40})")

FILLERS = {
    "[PHONE]": PHONE_RE,
    "[ID_CARD]": ID_CARD_RE,
    "[EMAIL]": EMAIL_RE,
}


def mask(text: str) -> tuple[str, dict[str, str]]:
    """返回 (脱敏后文本, 映射表)。映射表用于 unmask 回填。"""
    if not text:
        return "", {}
    mapping: dict[str, str] = {}
    out = text
    for placeholder, pattern in FILLERS.items():
        for i, m in enumerate(pattern.finditer(out)):
            key = f"{placeholder}_{i}"
            mapping[key] = m.group(0)
    # 逐个替换（保留映射）
    out = text
    for placeholder, pattern in FILLERS.items():
        idx = 0
        def _sub(m: re.Match) -> str:
            nonlocal idx
            key = f"{placeholder}_{idx}"
            idx += 1
            return key
        out = pattern.sub(_sub, out)
    # 地址脱敏（取关键词后整段替换）
    def _addr_sub(m: re.Match) -> str:
        key = f"[ADDR]_{len(mapping)}"
        mapping[key] = m.group(0)
        return key
    out = ADDR_RE.sub(_addr_sub, out)
    return out, mapping


def unmask(text: str, mapping: dict[str, str]) -> str:
    if not text or not mapping:
        return text
    out = text
    for key, val in mapping.items():
        out = out.replace(key, val)
    return out
