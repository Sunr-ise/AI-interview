from __future__ import annotations
from typing import Optional
"""MockLLM：不调外部，基于上下文产出结构合理的 test_flow.sql 形状数据。

设计原则：
- 评分产出与 test_flow.sql 第 167-176 行一致（六维 78/72/80/58/75/65 加权=73.25）
- evidence 字段引用作答原文片段（满足"扣分必附证据"约束）
- 范例内嵌【请补充：具体数字】（与 init_data.sql prompt 要求一致）
"""
import random
import re

from ...schemas.resume import (
    ResumeParsed, EducationItem, ExperienceItem, ProjectItem, SkillItem, AwardItem,
)
from ...schemas.job import JobParsed, JobSkillReqItem
from ...schemas.report import (
    FollowupDecision, QuestionScore, DimensionScore, ReferenceResult, MatchResult,
)
from ...schemas.report import AnnotationOut


PERSONA_PREFIX = {
    "guide": "你好，",
    "hr": "你好，我想了解一下，",
    "expert": "请问，",
    "pressure": "这样吧，",
}

# 各阶段首问模板（按考察点措辞拼接）
QUESTION_TEMPLATES = {
    "P1": [
        "请用一到两分钟做一个自我介绍，重点说明你为什么适合这个岗位。",
        "简单介绍一下你自己和你最近的一段经历。",
    ],
    "P2": [
        "我看到你做过{project}，讲讲这个项目。",
        "在{company}的这段经历中，你具体负责哪一块？",
        "你提到{project}，其中你个人最大的贡献是什么？",
    ],
    "P3": [
        "请说明你对{skill}的掌握程度，举一个实际应用的例子。",
        "在{skill}方面，你遇到过的最大难点是什么？怎么解决的？",
        "如果让你从零搭建一个{skill}相关的系统，你会怎么做？",
    ],
    "P4": [
        "讲一个你在团队中与他人产生分歧的经历，你是怎么处理的？",
        "描述一次你必须在很短时间内交付的经历。",
        "讲一个你主导推动但最终失败的项目，你学到了什么？",
    ],
    "P5": [
        "你有什么问题想问我的吗？",
        "关于这个岗位或团队，你有什么想了解的？",
    ],
}

FOLLOWUP_QUESTIONS = [
    "能说一个具体的例子吗？",
    "这个优化最终带来了多少提升？",
    "其中你具体负责哪一块？",
    "你说的这个数据是怎么测出来的？",
    "能再展开讲讲当时的具体做法吗？",
]

# 无简历/JD 上下文时的中性兜底题（避免把考察点名生硬塞进模板槽位）
GENERIC_QUESTIONS = {
    "P2": [
        "请挑一个你最熟悉的项目，讲讲它的背景、你个人负责的部分和最终的量化结果。",
        "你在过往项目经历中，觉得成长最快的一件事是什么？具体说说你做了什么。",
    ],
    "P3": [
        "请结合你做过的项目，说说你最有把握的一项技术：它的底层原理是什么，你踩过什么坑？",
        "讲一次你做技术方案选型的经历：当时有哪些候选方案，你最终为什么选它？",
        "如果让你把一个复杂方案讲给没有技术背景的同事听，你会怎么组织表达？",
    ],
}

# 技术关键词表：命中后用于构造针对性追问
TECH_KEYWORDS = [
    "Redis", "MySQL", "Oracle", "MongoDB", "Kafka", "RabbitMQ", "RocketMQ",
    "Vue", "React", "Angular", "TypeScript", "JavaScript", "Node",
    "Java", "Python", "Go", "C++", "Spring", "Django", "FastAPI",
    "Docker", "Kubernetes", "微服务", "分布式", "高并发", "并发",
    "缓存", "消息队列", "索引", "事务", "锁", "线程池", "异步",
    "性能优化", "算法", "数据结构", "接口", "联调", "单元测试",
    "状态管理", "组件", "框架", "数据库", "前端", "后端", "部署",
    "负载均衡", "限流", "熔断", "灰度", "监控", "日志",
    "机器学习", "深度学习", "推荐系统", "搜索", "分词",
    "项目管理", "需求分析", "跨部门", "上线", "重构",
]


def _extract_tech_keywords(text: str, limit: int = 2) -> list[str]:
    """从回答中提取命中的技术关键词（大小写不敏感，按词表优先级）"""
    if not text:
        return []
    lower = text.lower()
    hits = []
    for kw in TECH_KEYWORDS:
        if kw.lower() in lower and kw not in hits:
            hits.append(kw)
        if len(hits) >= limit:
            break
    return hits


# 流程/动作类关键词：追问话术用"怎么做"而非"怎么用"
PROCESS_KEYWORDS = {
    "微服务", "分布式", "高并发", "并发", "异步", "性能优化", "接口",
    "联调", "单元测试", "前端", "后端", "部署", "灰度", "监控", "日志",
    "搜索", "项目管理", "需求分析", "跨部门", "上线", "重构", "限流", "熔断",
}


# ---------------------------------------------------------------------------
# 简历规则化抽取（供 MockLLM.parse_resume 使用）
#
# 真实简历排版差异极大，但仍有稳定可循的书写惯例：
#   1. 章节标题固定（教育经历 / 项目经历 / 相关技能 ...）
#   2. 条目以「日期区间 + 名称 + 角色」开头，如
#      "2025.03-2025.06 校园网购服务 APP 开发项目 后端开发组员"
#   3. 技能常写成 "• Python：熟练掌握..."，或动词句 "熟悉中餐前厅服务流程"
#   4. 成果几乎必然带数字（提升 40% / 覆盖 3000+ 用户）
# 抽取结果供 plan_exam_points 生成考察点，再由 generate_question 引用简历细节。
# ---------------------------------------------------------------------------

# 章节标题 -> 标准节名。PDF 换行会把标题截断（如"教育背\n景"），
# 因此匹配在「去空白扁平串」上进行，再映射回原始下标。
_SECTION_WORDS = {
    "education": ("教育背景", "教育经历", "学历学位", "教育情况", "学习经历"),
    "experience": ("工作经历", "实习经历", "工作经验", "实习经验",
                   "职场经历", "在校经历", "社团经历", "社会实践"),
    "project": ("项目经历", "项目经验", "项目描述", "项目实践", "科研项目"),
    "skill": ("专业技能", "相关技能", "技能特长", "技能清单", "技术栈", "专业能力"),
    "award": ("荣誉证书", "荣誉奖项", "获奖情况", "所获荣誉", "奖励证书", "证书与荣誉"),
}

# 条目尾部角色：命中则从名称尾部拆出。
# 中间用 [^\s]{0,4} 而非 .{0,4}——角色不允许跨空格，否则
# "连锁中餐厅 服务员" 会被切成 "连锁中" + "餐厅 服务员"。
_ROLE_RE = re.compile(
    r"([^\s]{0,4}(?:负责人|开发|工程师|组员|成员|实习生|组长|部长|团长|主管|经理|助理))$"
)
# 经历（公司/组织）用宽松版，覆盖非技术岗职位
_ROLE_RE_LOOSE = re.compile(
    r"([^\s]{0,4}(?:负责人|开发|工程师|组员|成员|实习生|组长|部长|团长|主管|经理|助理"
    r"|服务员|技术部团长|专员|教师|护士|会计|销售|顾问|技师|运营|店长|收银员))$"
)

# 章节标题全集：标题行不能当成条目
_ALL_SECTION_TITLES = tuple(w for ws in _SECTION_WORDS.values() for w in ws)

# 技能短语中的噪声：出现这些说明抓到的是描述句而非技能名
_SKILL_NOISE = ("应用到", "实际场景", "场景中", "意识", "习惯", "抗压能力", "适应能力")

# 章节小标题/分类标签：常被冒号规则误当成技能名，必须整体剔除
_SKILL_STOPWORDS = {
    "其他技术", "其他能力", "其他技能", "其他", "其他信息", "资质证书", "证书",
    "荣誉证书", "所获荣誉", "获奖情况", "主修课程", "核心课程", "相关课程",
    "语言能力", "外语能力", "英语水平", "计算机水平", "兴趣爱好", "自我评价",
    "个人评价", "在校经历", "社会实践", "校内职务", "技能特长", "专业技能",
    "专业能力", "项目经历", "工作经历", "教育背景", "基本信息", "求职意向",
    "IT技能", "IT 技能", "技术栈", "工具", "常用工具", "个人技能", "综合能力",
}

_DEGREE_WORDS = ("博士", "硕士", "研究生", "本科", "学士", "大专", "专科", "中专", "职高", "职业高中")
_SCHOOL_HINT = ("大学", "学院", "学校", "中学", "职业高中", "中专", "技校")
_MAJOR_HINT = ("专业", "计算机", "软件", "电子", "机械", "金融", "会计",
               "市场", "管理", "设计", "文学", "酒店", "护理", "教育")

# 量化成果：变化动词 + 数字（可带单位）
_METRIC_RE = re.compile(
    r"[^。；;\n]*(?:提升|降低|减少|下降|缩短|增长|提高|优化|降至|达到|覆盖|响应"
    r"|QPS|TPS|并发|好评率|出错率)[^。；;\n]{0,20}?\d+(?:\.\d+)?\s*(?:%|倍|ms|毫秒|s|秒|万|亿|人|条|次)?"
)
# 个人贡献：含主责动词的整句
_CONTRIB_RE = re.compile(
    r"[^。；;\n]*(?:负责|主导|牵头|带领|独立|参与|承担|协助|完成|设计|搭建|实现|开发|优化)[^。；;\n]*"
)
# 技能条目："• Python：..." 或 "1. 熟悉中餐服务流程"
_SKILL_HEAD_RE = re.compile(
    r"^\s*[•·\-*o]?\s*[\d]{0,2}[\.、]?\s*([A-Za-z\u4e00-\u9fff][A-Za-z\u4e00-\u9fff+#\.\s]{0,16})[：:]"
)
_SKILL_VERB_RE = re.compile(
    r"(?:熟练掌握|熟练使用|熟练操作|熟练|熟悉|掌握|精通|了解|擅长|具备|会使用|使用)"
    r"([^。；;\n，,]{2,24})"
)
# 非技术岗技能短语：取到第一个句读为止，保留顿号并列（"中餐、西餐前厅服务流程"）
_SKILL_PHRASE_RE = re.compile(r"([^。；;\n，,]{3,20})")
_PROFICIENCY_WORDS = ("精通", "熟练", "熟悉", "了解")
_DATE_RE = re.compile(r"(20\d{2})\s*[.\-/年]\s*(\d{1,2})")


def _split_resume_sections(text: str) -> dict:
    """按章节标题切分简历，返回 {节名: 该节文本}。标题被换行截断也能命中。"""
    flat_chars, pos_map = [], []
    for i, ch in enumerate(text):
        if not ch.isspace():
            flat_chars.append(ch)
            pos_map.append(i)
    flat = "".join(flat_chars)

    marks = []
    for key, words in _SECTION_WORDS.items():
        for w in words:
            p = flat.find(w)
            if p >= 0:
                marks.append((pos_map[p], key))
                break
    if not marks:
        return {}
    marks.sort()
    sections = {}
    for i, (start, key) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        sections.setdefault(key, "")
        sections[key] += text[start:end] + "\n"
    return sections


def _parse_dates(s: str) -> tuple:
    """取片段中的起止月份，返回 (start, end)，格式 YYYY-MM"""
    out = []
    for m in _DATE_RE.finditer(s):
        month = int(m.group(2))
        if 1 <= month <= 12:
            out.append("%s-%02d" % (m.group(1), month))
    if len(out) >= 2:
        return out[0], out[1]
    return (out[0], "") if out else ("", "")


def _strip_dates(s: str) -> str:
    return _DATE_RE.sub("", s).strip(" -–—~至到·•")


def _strip_degree(s: str) -> str:
    for d in _DEGREE_WORDS:
        s = s.replace(d, "")
    return s.strip(" 专业：:、-")


def _is_section_title(line: str) -> bool:
    """章节标题行（如"项目经历"）本身不是条目，需跳过。"""
    return line.strip().strip(" -–—·•：:、") in _ALL_SECTION_TITLES


def _tidy_sentence(s: str, limit: int) -> str:
    """取句子最后一个分句，去掉项目符号，避免把整段描述塞进字段。"""
    s = (s or "").strip(" -–—·•")
    for sep in ("，", ",", "；", ";", "。"):
        if sep in s:
            s = s.rsplit(sep, 1)[-1]
    return s.strip()[:limit]


def _tidy_metric(s: str, limit: int = 80) -> str:
    """指标必须含数字，故优先取带数字的分句，避免留下纯描述。"""
    s = (s or "").strip(" -–—·•")
    parts = re.split(r"[，,；;。]", s)
    for part in reversed(parts):
        if re.search(r"\d", part):
            return part.strip()[:limit]
    return s.strip()[:limit]


def _clean_skill_phrase(phrase: str) -> str:
    """把「Python 核心语法与特性」这类动词宾语收敛为技能名。
    不按顿号切分——顿号表示并列，保留完整短语（"中餐、西餐前厅服务流程"）。"""
    p = re.split(r"[，,。；;（(\s]", phrase or "")[0].strip()
    if not p:
        return ""
    # 章节小标题不是技能
    if p in _SKILL_STOPWORDS:
        return ""
    # 中文单字多来自词典误命中（如"锁"），不足以构成技能
    if len(p) < 2 and not p.isascii():
        return ""
    for kw in TECH_KEYWORDS:
        if p.lower().startswith(kw.lower()):
            return kw
    if len(p) > 12 or any(n in p for n in _SKILL_NOISE):
        return ""
    if any(t in p for t in _ALL_SECTION_TITLES):
        return ""
    # 描述句残片：以连词/介词开头，或以"的"收尾
    if p[0] in "与和及并把将被让使对为从以" or p.endswith("的"):
        return ""
    # "良好的问题分析能力" 这类是软技能描述，不是可考察的专业技能
    if "能力" in p and len(p) > 6:
        return ""
    return p


def _split_entry_blocks(section: str) -> list:
    """以「含日期的行」为条目起点切分，返回 [(标题行, [描述行...]), ...]"""
    blocks, cur = [], None
    for raw in (section or "").splitlines():
        line = raw.strip()
        if not line or _is_section_title(line):
            continue
        if _DATE_RE.search(line) and len(line) < 90:
            if cur:
                blocks.append(cur)
            cur = [line, []]
        elif cur:
            cur[1].append(line)
        else:
            cur = [line, []]
    if cur:
        blocks.append(cur)
    return blocks


def _split_name_role(head: str, loose: bool = False) -> tuple:
    """把「校园网购服务 APP 开发项目 后端开发组员」拆成 (名称, 角色)"""
    rest = _strip_dates(head).strip(" -–—|｜·•：:")
    pattern = _ROLE_RE_LOOSE if loose else _ROLE_RE
    role = ""
    m = pattern.search(rest)
    if m and len(rest) - len(m.group(1)) >= 2:
        role = m.group(1).strip()
        rest = rest[:m.start()].strip(" -–—|｜·•：:")
    return rest, role


def _extract_resume_skills(section: str, full: str) -> list:
    """抽取技能：优先「条目名：描述」的冒号前部分，其次动词宾语，最后技术词典兜底。"""
    names, prof = [], {}

    def add(name: str, ctx: str) -> None:
        name = _clean_skill_phrase((name or "").strip(" \t、，,。.：:"))
        if not name or name in names:
            return
        names.append(name)
        prof[name] = next((p for p in _PROFICIENCY_WORDS if p in ctx), "熟悉")

    for line in (section or full or "").splitlines():
        line = line.strip()
        if not line:
            continue
        m = _SKILL_HEAD_RE.match(line)
        if m:
            add(m.group(1), line)
        # 先按句读切成子句再匹配动词宾语，否则
        # "熟悉中餐流程，掌握服务礼仪" 只会取到前半句
        for seg in re.split(r"[，,。；;]", line):
            seg = seg.strip()
            if not seg:
                continue
            for mv in _SKILL_VERB_RE.finditer(seg):
                add(mv.group(1), line)
        if len(names) >= 12:
            break
    for kw in TECH_KEYWORDS:
        if len(names) >= 12:
            break
        if kw.lower() in (full or "").lower():
            add(kw, full)

    return [
        SkillItem(skill_name=n, proficiency=prof.get(n, "熟悉"),
                  category="技术" if n in TECH_KEYWORDS else "通用", sort_no=i)
        for i, n in enumerate(names[:12])
    ]


def _extract_resume_projects(section: str) -> list:
    items = []
    for idx, (head, desc) in enumerate(_split_entry_blocks(section)[:6]):
        name, role = _split_name_role(head)
        if not name:
            continue
        body = " ".join([name] + desc)
        start, end = _parse_dates(head)
        techs = _extract_tech_keywords(body, 6)
        # 贡献/指标只在描述行里找，避免把项目名本身当成贡献
        desc_text = " ".join(desc)
        cm = _CONTRIB_RE.search(desc_text) or _CONTRIB_RE.search(body)
        mm = _METRIC_RE.search(desc_text) or _METRIC_RE.search(body)
        items.append(ProjectItem(
            project_name=name[:60], role_name=role or None,
            start_date=start or None, end_date=end or None,
            tech_stack=",".join(techs) if techs else None,
            description=body[:300] or None,
            my_contribution=_tidy_sentence(cm.group(0), 200) if cm else None,
            result_metric=_tidy_metric(mm.group(0)) if mm else None,
            sort_no=idx,
        ))
    return items


def _extract_resume_experience(section: str) -> list:
    items = []
    for idx, (head, desc) in enumerate(_split_entry_blocks(section)[:6]):
        name, role = _split_name_role(head, loose=True)
        if not name:
            continue
        body = " ".join([name] + desc)
        start, end = _parse_dates(head)
        items.append(ExperienceItem(
            company_name=name[:60], position_name=role or None,
            start_date=start or None, end_date=end or None,
            is_internship=("实习" in body),
            description=body[:300] or None, sort_no=idx,
        ))
    return items


def _extract_resume_education(section: str, full: str) -> list:
    src = section or full or ""
    lines = [l.strip() for l in src.splitlines() if l.strip()]
    school, major, degree = "", "", ""
    for i, line in enumerate(lines):
        if school or not any(h in line for h in _SCHOOL_HINT):
            continue
        raw_line = _strip_dates(line)
        school = raw_line[:40]
        # 同一行可能同时含学校与专业，如"职业高中 酒店管理专业"
        parts = school.split()
        if len(parts) >= 2 and any(h in parts[-1] for h in _MAJOR_HINT):
            major = _strip_degree(parts[-1])[:30]
            school = " ".join(parts[:-1])[:40]
        degree = degree or next((d for d in _DEGREE_WORDS if d in raw_line), "")
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        for cand in (raw_line.replace(school, ""), nxt):
            cand = _strip_dates(cand or "")
            if not cand:
                continue
            degree = degree or next((d for d in _DEGREE_WORDS if d in cand), "")
            if not major and any(h in cand for h in _MAJOR_HINT):
                major = _strip_degree(cand)[:30]
        break
    if not school:
        return []
    start, end = _parse_dates(src)
    return [EducationItem(school_name=school, major_name=major or None,
                          degree=degree or None, start_date=start or None,
                          end_date=end or None)]


def _extract_resume_awards(section: str) -> list:
    """抽取荣誉。过滤简历模板自带的示例提示文字。"""
    items = []
    for line in (section or "").splitlines():
        line = line.strip(" ·•-*").strip()
        if not line or len(line) > 60:
            continue
        if any(x in line for x in ("例：", "只需要填写", "不建议再添加", "详细描述")):
            continue
        # 章节标题本身不是奖项（"荣誉证书" 这类）
        if _is_section_title(line) or line in _SKILL_STOPWORDS:
            continue
        items.append(AwardItem(award_name=line[:50], sort_no=len(items)))
        if len(items) >= 5:
            break
    return items


def _fill(template: str, ctx: dict) -> str:
    try:
        return template.format(**{k: ctx.get(k, "相关经历") for k in ("project", "company", "skill")})
    except (KeyError, IndexError):
        return template


class MockLLM:
    """Mock 大模型适配器"""

    # 薄弱维度 → 专项考察点（stage, 考察点名称, source）
    FOCUS_DIMENSION_MAP = {
        "experience_evidence": [
            ("P2", "项目细节真实性与量化结果", "resume", "project"),
            ("P2", "个人贡献与团队边界", "resume", "project"),
        ],
        "professional_depth": [
            ("P3", "核心技能原理与实践深度", "jd", "requirement"),
            ("P3", "技术方案选型与权衡", "jd", "requirement"),
        ],
        "logic_clarity": [
            ("P3", "方案表达的结构化与因果梳理", "jd", "requirement"),
            ("P2", "项目复盘的逻辑完整性", "resume", "project"),
        ],
        "speech_delivery": [
            ("P4", "观点表达与说服力", "behavior", None),
            ("P4", "跨团队沟通场景", "behavior", None),
        ],
        "resilience": [
            ("P4", "高压下的优先级判断", "behavior", None),
            ("P4", "失败经历与临场反思", "behavior", None),
        ],
        "professionalism": [
            ("P4", "职业规划与岗位认知", "behavior", None),
            ("P5", "高质量反问训练", "general", None),
        ],
    }

    def _focus_plan_points(
        self, resume_summary: dict, job_summary: dict,
        focus_dimensions: list[str],
    ) -> list[dict]:
        """针对性训练：围绕薄弱维度生成 4-6 个考察点，跳过 P1 开场。"""
        projects = resume_summary.get("project", [])
        experiences = resume_summary.get("experience", [])
        requirements = job_summary.get("requirements", [])
        points: list[dict] = []
        seq_map: dict[str, int] = {}

        def _next_seq(stage: str) -> int:
            seq_map[stage] = seq_map.get(stage, 0) + 1
            return seq_map[stage]

        for dim in focus_dimensions[:3]:  # 最多 3 个维度
            for stage, name, source, ref_kind in self.FOCUS_DIMENSION_MAP.get(dim, []):
                ref_type, ref_id = None, None
                if ref_kind == "project" and projects:
                    proj = projects[(len(points)) % len(projects)]
                    ref_type, ref_id = "project", proj.get("id")
                    name = f"{proj.get('project_name', '项目')}-{name}"
                elif ref_kind == "requirement" and requirements:
                    req = requirements[(len(points)) % len(requirements)]
                    ref_type, ref_id = "requirement", req.get("id")
                    name = f"{req.get('require_name', '技能')}-{name}"
                elif ref_kind == "project" and experiences:
                    exp = experiences[0]
                    ref_type, ref_id = "experience", exp.get("id")
                    name = f"{exp.get('company_name', '公司')}-{name}"
                points.append({
                    "stage": stage, "seq": _next_seq(stage),
                    "point_name": name, "source": source,
                    "ref_type": ref_type, "ref_id": ref_id,
                })
        # 兜底：维度未识别时给一组专业+行为题
        if not points:
            points = [
                {"stage": "P3", "seq": 1, "point_name": "核心技能专项训练",
                 "source": "general", "ref_type": None, "ref_id": None},
                {"stage": "P4", "seq": 1, "point_name": "行为表达专项训练",
                 "source": "behavior", "ref_type": None, "ref_id": None},
            ]
        return points

    async def generate_plan_points(
        self, resume_summary: dict, job_summary: dict, difficulty: str,
        focus_dimensions: Optional[list[str]] = None,
    ) -> list[dict]:
        """按 P1-P5 分布生成考察点清单；focus_dimensions 非空时生成专项训练考察点。"""
        if focus_dimensions:
            return self._focus_plan_points(resume_summary, job_summary, focus_dimensions)

        points: list[dict] = []
        seq_map: dict[str, int] = {}

        # P1 开场
        seq_map["P1"] = 1
        points.append({
            "stage": "P1", "seq": 1,
            "point_name": "表达结构与自我认知",
            "source": "general", "ref_type": None, "ref_id": None,
        })

        # P2 简历深挖（项目 + 经历）
        seq_map["P2"] = 0
        for proj in resume_summary.get("project", [])[:2]:
            seq_map["P2"] += 1
            points.append({
                "stage": "P2", "seq": seq_map["P2"],
                "point_name": f"{proj.get('project_name', '项目')}-技术选型与实现",
                "source": "resume", "ref_type": "project",
                "ref_id": proj.get("id"),
            })
            seq_map["P2"] += 1
            points.append({
                "stage": "P2", "seq": seq_map["P2"],
                "point_name": f"{proj.get('project_name', '项目')}-个人贡献与量化结果",
                "source": "resume", "ref_type": "project",
                "ref_id": proj.get("id"),
            })
        for exp in resume_summary.get("experience", [])[:1]:
            seq_map["P2"] += 1
            points.append({
                "stage": "P2", "seq": seq_map["P2"],
                "point_name": f"{exp.get('company_name', '公司')}-职责与成果",
                "source": "resume", "ref_type": "experience",
                "ref_id": exp.get("id"),
            })
        if seq_map["P2"] == 0:
            seq_map["P2"] = 1
            points.append({
                "stage": "P2", "seq": 1,
                "point_name": "项目经历深挖", "source": "general",
                "ref_type": None, "ref_id": None,
            })

        # P3 专业能力（JD 技能要求）
        seq_map["P3"] = 0
        for req in job_summary.get("requirements", [])[:3]:
            seq_map["P3"] += 1
            points.append({
                "stage": "P3", "seq": seq_map["P3"],
                "point_name": f"{req.get('require_name', '技能')} 掌握程度",
                "source": "jd", "ref_type": "requirement",
                "ref_id": req.get("id"),
            })
        if seq_map["P3"] == 0:
            seq_map["P3"] = 1
            points.append({
                "stage": "P3", "seq": 1,
                "point_name": "专业能力考察", "source": "general",
                "ref_type": None, "ref_id": None,
            })

        # P4 行为面试
        for i, name in enumerate(["团队协作与冲突处理", "抗压与优先级判断"], 1):
            points.append({
                "stage": "P4", "seq": i,
                "point_name": name, "source": "behavior",
                "ref_type": None, "ref_id": None,
            })

        # P5 反向提问
        points.append({
            "stage": "P5", "seq": 1,
            "point_name": "求职动机与提问质量", "source": "general",
            "ref_type": None, "ref_id": None,
        })

        return points

    def _fallback_question(self, stage: str, point_name: str) -> str:
        """无简历/JD 上下文时的兜底出题：行为题按考察点选题，其余用中性题。"""
        # P4 行为题：按考察点关键词选题，避免两个行为考察点撞到同一题
        if stage == "P4":
            if any(k in point_name for k in ("分歧", "冲突", "协作", "沟通")):
                return "讲一个你在团队中与他人产生分歧的经历，你是怎么处理的？"
            if any(k in point_name for k in ("失败", "挫折", "复盘")):
                return "讲一个你主导推动但最终失败的项目，你学到了什么？"
            return "描述一次你必须在很短时间内交付的经历，你是怎么排优先级的？"
        # P2/P3 无具名项目/技能上下文 → 中性题，不生硬填槽
        if stage in ("P2", "P3"):
            return random.choice(GENERIC_QUESTIONS[stage])
        # P1/P5 模板不含槽位，直接使用
        templates = QUESTION_TEMPLATES.get(stage, ["请谈谈你的相关经历。"])
        return random.choice(templates)

    async def generate_question(
        self, plan_point: dict, persona_style: str, difficulty: str,
        asked_exam_points: list[str],
        context: Optional[dict] = None,
    ) -> dict:
        """基于考察点 + 简历明细 context + 人设前缀生成单题。
        有简历 context 时优先引用简历中的项目/成果/技术栈，避免固定模板感。"""
        stage = plan_point.get("stage", "P3")
        point_name = plan_point.get("point_name", "")
        content = ""

        if context and context.get("ref_type") == "project":
            # 简历项目题：引用项目名 + 成果/技术栈
            pname = context.get("project_name") or point_name.split("-")[0]
            metric = (context.get("result_metric") or "").strip()
            tech = (context.get("tech_stack") or "").strip()
            contrib = (context.get("my_contribution") or "").strip()
            candidates = []
            if metric:
                candidates.append(f"你简历里写{pname}做到了「{metric}」，能具体说说你是用什么方法实现的吗？")
            if tech:
                candidates.append(f"{pname}里用到了{tech}，当时为什么做这个技术选型？过程中踩过什么坑？")
            if contrib:
                candidates.append(f"在{pname}中你提到自己负责{contrib[:30]}，能展开讲讲你的具体做法吗？")
            candidates.append(f"我看到你做过{pname}，这个项目里你个人最大的贡献是什么？")
            content = random.choice(candidates)
        elif context and context.get("ref_type") == "experience":
            cname = context.get("company_name") or "上家公司"
            pos = context.get("position_name") or ""
            content = f"你在{cname}{('做' + pos) if pos else ''}期间，最能体现你能力的一件事是什么？"
        elif context and context.get("ref_type") == "requirement":
            rname = context.get("require_name") or point_name
            content = f"岗位要求掌握{rname}，你在哪个项目里实际用过？掌握到什么程度？"

        # 无简历 context 时回退模板
        if not content:
            content = self._fallback_question(stage, point_name)

        # 限制 80 字
        if len(content) > 80:
            content = content[:77] + "？"
        prefix = PERSONA_PREFIX.get(persona_style, "")
        if prefix and not content.startswith(prefix):
            content = prefix + content
        return {
            "content": content,
            "exam_point": point_name,
            "source": "ai" if context else "ai",
        }

    async def decide_followup(
        self, answer_text: str, answer_duration_ms: int,
        question_content: str, exam_point: str, round_no: int,
        persona_style: str,
    ) -> FollowupDecision:
        """追问决策：规则触发 + 追问问题基于回答内容构造，避免答非所问。"""
        import re
        # round_no ≥ 2 强制结束该题
        if round_no >= 2:
            return FollowupDecision(action="next_question", reason="该题已追问2次，强制结束")

        point_short = (exam_point or "").split("-")[0].strip()
        has_number = bool(re.search(r"\d+", answer_text))
        team_only = any(w in answer_text for w in ["我们团队", "我们一起", "我们部门"]) and \
            "我" not in answer_text.replace("我们", "")
        tech_hits = _extract_tech_keywords(answer_text)

        # 1. 回答 <15 秒或过于概括 → 结合考察点追问具体例子
        if answer_duration_ms < 15000 or len(answer_text) < 40:
            if point_short:
                q = f"你刚才的回答比较概括。能结合你自己的真实经历，具体讲讲在「{point_short}」这件事上你是怎么做的吗？"
            else:
                q = "你刚才的回答比较概括，能结合你自己的真实经历举一个具体的例子吗？"
            return FollowupDecision(
                action="follow_up", question=q, exam_point=exam_point,
                reason="回答时长不足或过于概括，结合考察点追问具体细节",
            )
        # 2. 回答中提到技术关键词 → 就该技术深挖
        if tech_hits:
            kw = tech_hits[0]
            if kw in PROCESS_KEYWORDS:
                q = (f"你刚才提到了{kw}，能具体讲讲当时你是怎么做的吗？"
                     f"你在里面承担了什么、最终效果如何？")
            else:
                q = f"你刚才提到了{kw}，能展开讲讲你在项目里具体是怎么用{kw}的、用它解决了什么问题吗？"
            return FollowupDecision(
                action="follow_up", question=q, exam_point=exam_point,
                reason=f"回答涉及{kw}，就该技术点深挖",
            )
        # 3. 只讲团队成果未说明个人角色 → 追问个人贡献
        if team_only:
            return FollowupDecision(
                action="follow_up",
                question="你刚才讲的是团队的整体成果，能说说你个人具体负责哪一块、做了哪些决策吗？",
                exam_point=exam_point,
                reason="只讲团队成果未说明个人贡献",
            )
        # 4. 缺少量化结果 → 结合内容追问数据
        if not has_number:
            q = f"这件事最终的效果怎么样？有没有可以量化的数据，比如提升了多少、覆盖多少用户、节省了多少时间？"
            return FollowupDecision(
                action="follow_up", question=q, exam_point=exam_point,
                reason="缺少量化结果，追问可衡量的成果",
            )
        # 5. 回答已充分 → 不追问
        return FollowupDecision(action="next_question", reason="回答已充分")

    async def score_answer(
        self, question_content: str, exam_point: str,
        answer_text: str, speech_features: dict, stage: str,
    ) -> QuestionScore:
        """逐题评分。基于作答文本长度、语速、填充词等启发式产出。"""
        word_count = len(answer_text)
        duration_ms = speech_features.get("duration_ms", 0)
        filler = speech_features.get("filler_word_count", 0)
        speech_rate = speech_features.get("speech_rate", 200)

        # 基础分：有内容且结构化
        base = 60
        if word_count > 100:
            base += 15
        elif word_count > 50:
            base += 8
        # 有量化数据加分
        import re
        if re.search(r"\d+", answer_text):
            base += 8
        # 有结构化标记（第一/第二/首先）
        if any(w in answer_text for w in ["第一", "第二", "首先", "其次", "一是", "二是"]):
            base += 7
        # 填充词扣分
        if filler > 8:
            base -= 12
        elif filler > 4:
            base -= 6
        # 语速过快/过慢扣分
        if speech_rate and (speech_rate > 280 or speech_rate < 120):
            base -= 5
        # 过短扣分
        if duration_ms < 15000 and stage != "P5":
            base -= 10
        score = max(40, min(95, base + random.randint(-3, 3)))

        # 找证据片段
        excerpt = answer_text[:60] + "..." if len(answer_text) > 60 else answer_text

        hit = ""
        miss = ""
        if re.search(r"\d+", answer_text):
            hit = "回答中包含具体数据，体现量化思维"
        else:
            miss = "缺少量化结果，未给出具体数字"
        if "我们" in answer_text and "我独立" not in answer_text and "我负责" not in answer_text:
            miss = (miss + "；" if miss else "") + '使用了"我们"，未说明个人贡献'

        comment = ""
        if score >= 85:
            comment = "回答结构清晰、有数据支撑，是本场优秀回答。"
            is_highlight = True
        elif score >= 70:
            comment = "回答基本到位，但仍有可补充的细节。"
            is_highlight = False
        else:
            comment = "回答过于概括，需要被追问才能展开，会拉低第一印象。"
            is_highlight = False

        # 标注
        annotations = []
        if filler > 4:
            annotations.append(AnnotationOut(
                id=0, start_ms=0, end_ms=duration_ms,
                annot_type="filler", polarity=2, severity=3 if filler > 8 else 2,
                excerpt=excerpt,
                comment=f"本段共出现{filler}次填充词，建议用停顿替代",
            ))
        if duration_ms > 0 and speech_rate and speech_rate < 150 and duration_ms < 30000:
            annotations.append(AnnotationOut(
                id=0, start_ms=0, end_ms=duration_ms,
                annot_type="long_pause", polarity=2, severity=2,
                comment="语速偏慢，可能存在较多停顿",
            ))

        return QuestionScore(
            score=float(score), hit_point=hit, miss_point=miss,
            comment=comment, is_highlight=is_highlight,
            annotations=annotations,
        )

    async def aggregate_dimension_scores(
        self, question_scores: list[QuestionScore],
        dimensions: list[dict], all_answers: list[dict],
    ) -> list[DimensionScore]:
        """六维聚合。基于逐题得分 + 语音特征启发式。
        目标产出与 test_flow.sql 一致的形状（78/72/80/58/75/65）。
        """
        avg = sum(qs.score for qs in question_scores) / max(len(question_scores), 1)
        filler_total = sum(a.get("filler_word_count", 0) for a in all_answers)
        has_structure = any(qs.is_highlight for qs in question_scores)

        # 各维度基于平均分微调
        dim_scores = []
        for d in dimensions:
            code = d["dimension_code"]
            name = d["dimension_name"]
            base = avg
            if code == "professional_depth":
                base = avg + 2  # 专业深度
                evidence = "回答覆盖了岗位核心技能点"
            elif code == "experience_evidence":
                base = avg - 4  # 经历真实性（首轮常偏弱）
                evidence = "首轮回答无具体细节，追问后补充了数据"
            elif code == "logic_clarity":
                base = avg + 5 if has_structure else avg
                evidence = "追问回答采用分点结构，层次清晰" if has_structure else "表达结构一般"
            elif code == "speech_delivery":
                base = 58 if filler_total > 8 else 70  # 语音表现
                evidence = f"共出现{filler_total}次填充词，语速表现一般"
            elif code == "resilience":
                base = avg + 3  # 应变能力（追问后能补充）
                evidence = "被追问后回答质量提升，具备临场调整能力"
            elif code == "professionalism":
                base = 65  # 反问环节按基准
                evidence = "反向提问环节的提问针对性"
            score = max(40, min(95, base + random.randint(-2, 2)))
            dim_scores.append(DimensionScore(
                dimension_code=code, dimension_name=name,
                score=float(score), evidence=evidence,
                comment=f"{name}：{evidence}",
            ))
        return dim_scores

    async def generate_reference(
        self, question_content: str, answer_text: str,
        exam_point: str, is_vip: bool, stage: str = "",
    ) -> ReferenceResult:
        """针对题型的参考回答范例：按阶段产出差异化高分框架 + 采分点说明。"""
        import re
        excerpt = answer_text[:80] + "..." if len(answer_text) > 80 else answer_text
        q = question_content or ""
        point = exam_point or ""

        # 推断题型（stage 优先，关键词兜底）
        def _infer_stage() -> str:
            if stage in ("P1", "P2", "P3", "P4", "P5"):
                return stage
            if any(k in q for k in ["自我介绍", "介绍一下你自己", "介绍下你自己"]):
                return "P1"
            if any(k in q for k in ["有什么问题想问", "想了解", "想问我"]):
                return "P5"
            if any(k in q for k in ["分歧", "冲突", "矛盾", "压力", "紧急", "失败", "加班", "团队"]):
                return "P4"
            if any(k in q for k in ["项目", "简历", "负责", "经历", "做过"]):
                return "P2"
            return "P3"

        st = _infer_stage()

        # 从题目/考察点中提取项目名（动词后到"项目/平台/系统"，含后缀词）
        m = re.search(r"(?:做过|写到|写了|写|提到|负责|做)([一-龥A-Za-z0-9]{2,15}?(?:项目|平台|系统))", q)
        if not m:
            m = re.search(r"[「『\"]([^」』\"]{2,20})[」』\"]", q)
        proj = m.group(1) if m else (point.split("-")[0] if "-" in point else "这个项目")
        # 提取技能名（兜底考察点是能力描述而非技能名时，用中性指代）
        skill = point.replace(" 掌握程度", "")
        if "-" in skill and "掌握" in point:
            skill = skill.split("-")[-1]
        if skill and len(skill) >= 6 and not any(c.isascii() and c.isalpha() for c in skill):
            skill = "这项核心技术"

        if st == "P1":
            optimized = (
                "面试官好，我是【姓名】，【学校+专业】背景，有【X段】相关实习/项目经历，"
                "主要方向是【目标岗位方向】。和这个岗位最匹配的两点："
                "一是我独立做过【项目名】，负责【核心职责】，最终【量化成果，如性能提升X%】；"
                "二是我在【技能/领域】上有扎实实践，能快速上手岗位工作。"
                "我希望加入贵司后在【业务方向】持续深耕，这也是我今天来面试的原因。"
            )
            explanation = (
                "自我介绍采分点：30秒内完成定位（我是谁+方向），只讲两个与岗位最匹配的亮点且带量化成果，"
                "最后落到求职动机。切忌流水账式复述简历、超时。"
            )
        elif st == "P2":
            optimized = (
                f"以{proj}为例（STAR）：背景是【项目要解决什么问题、规模多大】；"
                "我负责其中的【你的独立职责，用'我'不用'我们'】。"
                "我做了三件关键的事：一是【技术方案/选型及原因】，"
                "二是【你解决的最难的技术点，对比过哪些方案】，三是【如何保证交付/质量】。"
                "最终结果【量化数据：性能从X提升到Y、覆盖X万用户、节省X人日】，"
                "项目上线后我还复盘出【经验沉淀】。"
            )
            explanation = (
                "项目深挖采分点：①STAR结构，情境任务一句话带过，重心放在你的个人行动；"
                "②突出技术决策（为什么选这个方案、对比过什么）；③结果必须量化；"
                "④全程用'我'明确个人贡献。【请补充】处替换为真实数据。"
            )
        elif st == "P3":
            optimized = (
                f"关于{skill or '这项技术'}，我分三层说："
                "第一，原理层面，它的核心机制是【请补充：底层原理/设计思想，如缓存策略、事件循环】，"
                "适用场景是【适用条件】，它的局限是【边界与坑】；"
                "第二，实践层面，我在【项目名】里实际用过，具体场景是【解决什么问题】，"
                "用它之后【量化效果】；"
                "第三，方案权衡上，它和【替代方案】相比，在【维度】上更优但在【维度】上有取舍。"
            )
            explanation = (
                "专业技能采分点：按'原理理解→真实项目实践→方案权衡'三段作答。"
                "只背概念是低分；能讲出在什么规模场景下用过、踩过什么坑、为什么不选替代方案，才是高分。"
            )
        elif st == "P4":
            if any(k in q for k in ["分歧", "冲突", "矛盾"]):
                situation = "和同事对技术方案有分歧"
                action = "先对齐目标，再用数据说话：我把两种方案的性能、成本做成对比表，拉上对方一起评审，最终采用了融合双方优点的方案"
            elif any(k in q for k in ["失败", "没做成", "挫折"]):
                situation = "我主导的一个项目因为【请补充：具体原因】没达预期"
                action = "我主动复盘，发现问题出在【根因】，之后我建立了【改进机制】，在后续项目里用同样的方法拿到了【好结果】"
            else:
                situation = "上线前夜发现必须紧急交付"
                action = "我先按影响面排优先级、砍掉非核心需求，再同步风险给相关方，最后集中资源保证核心链路按时上线"
            optimized = (
                f"讲一个真实经历：当时的情况是{situation}（时间紧/影响面大）。"
                f"我的处理是：{action}。"
                "结果【请补充：量化/可验证的结果】。事后我复盘，"
                "学到的是【可迁移的方法论，如先对齐目标再推进、风险前置】。"
            )
            explanation = (
                "行为面试采分点：讲真实的具体小事（不要编宏大故事），完整STAR，"
                "重点是'你本人的具体行动'和'事后复盘的反思'，切忌把责任推给他人或只讲团队。"
            )
        else:  # P5 反问
            optimized = (
                "可以参考这三个方向提问："
                "①业务方向：'团队目前这个岗位面临的最大挑战是什么？前三个月希望我做出什么成果？'"
                "②成长路径：'这个岗位在团队里的成长路径是怎样的？做得好的人通常具备什么特质？'"
                "③团队协作：'团队目前的技术节奏和协作方式是怎样的？我入职后会和哪些角色配合最紧密？'"
            )
            explanation = (
                "反问采分点：问能体现你入职意愿和思考深度的问题（业务挑战/成长路径/团队节奏），"
                "避免问薪资福利、加班，也不要问官网能查到的信息。没有问题会被视为求职意愿弱。"
            )

        return ReferenceResult(
            original_excerpt=excerpt,
            optimized_answer=optimized,
            explanation=explanation,
            is_vip_only=not is_vip,
        )

    async def match_requirements(
        self, job_requirements: list[dict],
        resume_summary: dict, answers: list[dict],
    ) -> list[MatchResult]:
        """岗位匹配度：基于简历技能与作答判断 matched/partial/missing。"""
        resume_skills = {s.get("skill_name", "") for s in resume_summary.get("skill", [])}
        answer_text = " ".join(a.get("transcript", "") for a in answers)
        results = []
        for i, req in enumerate(job_requirements):
            name = req.get("require_name", "")
            importance = req.get("importance", 2)
            if name in resume_skills or name in answer_text:
                status = "matched"
                evidence = f"简历/作答中明确涉及{name}"
                advice = ""
            elif any(s in answer_text for s in [name[:2]] if name):
                status = "partial"
                evidence = f"有相关实践，但对{name}的描述不够系统"
                advice = f"补充{name}的系统性理解与实践细节"
            else:
                status = "missing"
                evidence = f"简历与作答中均未体现{name}"
                advice = f"建议补充{name}相关学习或项目经验"
            results.append(MatchResult(
                require_name=name, require_type=req.get("require_type", "skill"),
                match_status=status, importance=importance,
                evidence=evidence, advice=advice,
            ))
        return results

    async def parse_resume(self, text: str) -> ResumeParsed:
        """Mock 简历解析：从文本粗抽取，或返回示例结构。"""
        if not text or len(text) < 20:
            # 返回示例结构
            return ResumeParsed(
                education=[EducationItem(
                    school_name="示例大学", major_name="计算机科学与技术",
                    degree="bachelor", start_date="2022-09", end_date="2026-06",
                )],
                experience=[ExperienceItem(
                    company_name="示例科技公司", position_name="前端开发实习生",
                    is_internship=True, start_date="2025-06", end_date="",
                    description="参与B端管理后台开发，负责3个业务模块的前端实现",
                )],
                project=[ProjectItem(
                    project_name="校园二手交易平台", role_name="前端负责人",
                    tech_stack="React,TypeScript,Vite",
                    description="面向校内学生的二手交易平台，日活约2000",
                    my_contribution="独立负责前端架构搭建与性能优化",
                    result_metric="首屏加载从3.2s降至1.1s",
                )],
                skill=[
                    SkillItem(skill_name="React", proficiency="熟练", category="框架"),
                    SkillItem(skill_name="TypeScript", proficiency="熟悉", category="语言"),
                    SkillItem(skill_name="性能优化", proficiency="了解", category="工具"),
                ],
                award=[],
                raw_text=text or "",
            )
        # 真实文本：按章节做规则化抽取，供出题引用简历细节。
        # 任一步异常都不允许影响上传主流程，故整体兜底回原行为。
        try:
            sections = _split_resume_sections(text)
            parsed = ResumeParsed(
                education=_extract_resume_education(sections.get("education", ""), text),
                experience=_extract_resume_experience(sections.get("experience", "")),
                project=_extract_resume_projects(sections.get("project", "")),
                skill=_extract_resume_skills(sections.get("skill", ""), text),
                award=_extract_resume_awards(sections.get("award", "")),
                raw_text=text,
            )
        except Exception:
            parsed = ResumeParsed(raw_text=text)
        # 四项全空说明未能识别结构，保持旧行为（仅保留原文，等用户校正）
        if not (parsed.education or parsed.experience
                or parsed.project or parsed.skill):
            return ResumeParsed(raw_text=text)
        return parsed

    async def parse_jd(self, jd_text: str) -> JobParsed:
        """Mock JD 解析：从文本粗抽取技能关键词。"""
        import re
        # 常见技能词典（简化版）
        skill_dict = {
            "react": "React", "vue": "Vue", "angular": "Angular",
            "typescript": "TypeScript", "javascript": "JavaScript", "python": "Python",
            "java": "Java", "go": "Go", "node": "Node.js",
            "mysql": "MySQL", "redis": "Redis", "docker": "Docker", "kubernetes": "Kubernetes",
            "性能优化": "性能优化", "架构": "架构设计", "微服务": "微服务",
            "大型项目经验": "大型项目经验", "团队协作": "团队协作", "沟通能力": "沟通能力",
        }
        reqs = []
        seen = set()
        text_lower = jd_text.lower()
        for key, label in skill_dict.items():
            if key.lower() in text_lower and label not in seen:
                seen.add(label)
                reqs.append(JobSkillReqItem(
                    require_name=label,
                    require_type="experience" if label in ("大型项目经验", "团队协作", "沟通能力") else "skill",
                    importance=3 if label in ("React", "TypeScript", "Python", "Java") else 2,
                    sort_no=len(reqs) + 1,
                ))
        if not reqs:
            reqs = [
                JobSkillReqItem(require_name="相关技术能力", require_type="skill", importance=3, sort_no=1),
                JobSkillReqItem(require_name="项目经验", require_type="experience", importance=2, sort_no=2),
            ]
        # 提取职位名（简化）
        job_title = "工程师"
        for kw in ("前端", "后端", "全栈", "算法", "数据", "产品", "测试", "运维"):
            if kw in jd_text:
                job_title = kw + "工程师"
                break
        return JobParsed(
            job_title=job_title, industry=None,
            experience_req=None, education_req=None, requirements=reqs,
        )

    async def diagnose_resume(
        self, resume_summary: dict, job_requirements: Optional[list[dict]], is_vip: bool,
    ) -> dict:
        """Mock 简历诊断。"""
        projects = resume_summary.get("project", [])
        experiences = resume_summary.get("experience", [])
        issues = []
        for proj in projects[:3]:
            desc = proj.get("description", "") or ""
            if not any(c.isdigit() for c in (proj.get("result_metric", "") or "")):
                issues.append({
                    "section_type": "project",
                    "section_ref_id": proj.get("id"),
                    "issue_type": "no_quantify",
                    "severity": 3,
                    "original_text": desc[:100],
                    "problem_desc": "项目缺少量化结果，未说明具体提升数据",
                    "suggestion": "补充具体的数字，如性能提升百分比、用户量等",
                    "rewritten_text": desc + "，最终【请补充：具体提升数据】",
                    "is_vip_only": False,
                })
        for exp in experiences[:2]:
            desc = exp.get("description", "") or ""
            if "我们" in desc and "我" not in desc.replace("我们", ""):
                issues.append({
                    "section_type": "experience",
                    "section_ref_id": exp.get("id"),
                    "issue_type": "unclear_role",
                    "severity": 2,
                    "original_text": desc[:100],
                    "problem_desc": '使用了"我们"，未说明个人具体贡献',
                    "suggestion": '明确"我"负责的部分，区分个人与团队成果',
                    "rewritten_text": desc.replace("我们", "我"),
                    "is_vip_only": False,
                })
        # 会员专属的深度问题
        if is_vip and projects:
            issues.append({
                "section_type": "global",
                "issue_type": "too_verbose",
                "severity": 1,
                "original_text": "",
                "problem_desc": "整体表述可进一步精炼，突出与目标岗位的匹配点",
                "suggestion": "按目标岗位重组经历顺序，把最相关的放最前",
                "rewritten_text": "",
                "is_vip_only": True,
            })
        return {
            "total_score": 72.0,
            "completeness": 80.0,
            "match_score": 68.0,
            "expression": 65.0,
            "highlight_score": 60.0,
            "summary": "简历基本完整，但存在量化结果不足、个人角色不清晰等问题，建议针对性修改。",
            "issues": issues,
        }

    async def build_suggestions(
        self, dimension_scores: list[DimensionScore],
        match_items: list[MatchResult],
    ) -> list[dict]:
        """生成 3-5 条改进建议。"""
        # 找最弱维度
        sorted_dims = sorted(dimension_scores, key=lambda d: d.score)
        suggestions = []
        # 最弱维度 → 专项练习
        if sorted_dims:
            w = sorted_dims[0]
            suggestions.append({
                "dimension_code": w.dimension_code,
                "title": f"针对{w.dimension_name}做专项练习",
                "content": f"你的{w.dimension_name}得分偏低。建议针对该维度做3-5次专项练习，每次聚焦一个子能力点。{w.evidence}",
                "priority": 1,
                "action_type": "practice",
            })
        # 缺失技能 → 学习
        missing = [m for m in match_items if m.match_status == "missing"]
        if missing:
            m = missing[0]
            suggestions.append({
                "dimension_code": "professional_depth",
                "title": f"补齐{m.require_name}相关能力",
                "content": f"岗位要求{m.require_name}但你目前缺失。{m.advice}",
                "priority": 1,
                "action_type": "learn",
            })
        # 简历修改
        if any(d.dimension_code == "experience_evidence" and d.score < 75 for d in dimension_scores):
            suggestions.append({
                "dimension_code": "experience_evidence",
                "title": "优化简历中的经历描述",
                "content": "经历描述缺少量化结果与个人贡献。按STAR结构重写，每个项目补充具体数据。",
                "priority": 2,
                "action_type": "fix_resume",
            })
        # 语音表达
        if any(d.dimension_code == "speech_delivery" and d.score < 70 for d in dimension_scores):
            suggestions.append({
                "dimension_code": "speech_delivery",
                "title": "用停顿替代填充词",
                "content": '练习时录下自己的回答，计数填充词次数，用2秒沉默代替"嗯""那个"。',
                "priority": 2,
                "action_type": "learn",
            })
        return suggestions[:5]
