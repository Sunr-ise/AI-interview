from __future__ import annotations
"""AI 适配层抽象协议：契约即文档。

所有方法返回 Pydantic 模型，Mock 与真实实现返回相同类型，调用方无感知。
"""
from typing import Protocol, runtime_checkable, Optional

from ..schemas.resume import ResumeParsed
from ..schemas.job import JobParsed
from ..schemas.report import (
    FollowupDecision, QuestionScore, DimensionScore,
    ReferenceResult, MatchResult,
)


@runtime_checkable
class LLMAdapter(Protocol):
    """大模型适配器：题目生成/追问决策/评分/范例/简历解析/诊断"""

    async def generate_plan_points(
        self,
        resume_summary: dict,
        job_summary: dict,
        difficulty: str,
        focus_dimensions: Optional[list[str]] = None,
    ) -> list[dict]:
        """开面时预生成考察点清单。
        focus_dimensions 非空时生成针对性训练考察点。
        返回 [{stage, seq, point_name, source, ref_type, ref_id}]
        """
        ...

    async def generate_question(
        self,
        plan_point: dict,
        persona_style: str,
        difficulty: str,
        asked_exam_points: list[str],
        context: Optional[dict] = None,
    ) -> dict:
        """生成单题。context 为简历/JD 明细（项目/经历/技能要求）。
        返回 {content, exam_point, source}
        """
        ...

    async def decide_followup(
        self,
        answer_text: str,
        answer_duration_ms: int,
        question_content: str,
        exam_point: str,
        round_no: int,
        persona_style: str,
    ) -> FollowupDecision:
        """追问决策。返回 action: follow_up|next_question|next_stage|finish"""
        ...

    async def score_answer(
        self,
        question_content: str,
        exam_point: str,
        answer_text: str,
        speech_features: dict,
        stage: str,
    ) -> QuestionScore:
        """逐题评分。score 0-100，evidence 引用原话。"""
        ...

    async def aggregate_dimension_scores(
        self,
        question_scores: list[QuestionScore],
        dimensions: list[dict],
        all_answers: list[dict],
    ) -> list[DimensionScore]:
        """六维聚合评分。返回 [{dimension_code, dimension_name, score, evidence, comment}]"""
        ...

    async def generate_reference(
        self,
        question_content: str,
        answer_text: str,
        exam_point: str,
        is_vip: bool,
        stage: str = "",
    ) -> ReferenceResult:
        """针对题目的参考回答范例。按阶段/题型产出差异化高分回答框架，
        optimized_answer 内嵌【请补充：具体数字】占位。"""
        ...

    async def match_requirements(
        self,
        job_requirements: list[dict],
        resume_summary: dict,
        answers: list[dict],
    ) -> list[MatchResult]:
        """岗位匹配度分析。返回每项 matched/partial/missing。"""
        ...

    async def parse_resume(self, text: str) -> ResumeParsed:
        """简历解析为结构化 JSON。"""
        ...

    async def diagnose_resume(
        self,
        resume_summary: dict,
        job_requirements: Optional[list[dict]],
        is_vip: bool,
    ) -> dict:
        """简历诊断。返回 {total_score, completeness, match_score, expression,
        highlight_score, summary, issues: [{section_type, issue_type, severity,
        original_text, problem_desc, suggestion, rewritten_text, is_vip_only}]}
        """
        ...

    async def build_suggestions(
        self,
        dimension_scores: list[DimensionScore],
        match_items: list[MatchResult],
    ) -> list[dict]:
        """生成 3-5 条改进建议。返回 [{dimension_code, title, content, priority, action_type}]"""
        ...


@runtime_checkable
class ASRAdapter(Protocol):
    """语音转写适配器"""

    async def transcribe(self, audio_data: Optional[bytes], fallback_text: str = "") -> str:
        """转写音频。MVP 直接返回 fallback_text（前端已用 textarea 收集）。"""
        ...


