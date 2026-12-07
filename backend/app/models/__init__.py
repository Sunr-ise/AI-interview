"""按域汇总导出所有 ORM 模型"""
from .base import Base, SoftDeleteMixin, TimestampMixin
from .user import User, UserAuth, SmsVerifyCode, UserConsent
from .membership import (
    MembershipPlan, UserSubscription, UsageQuota, OrderInfo, PaymentRecord,
)
from .resume import (
    Resume, ResumeEducation, ResumeExperience, ResumeProject,
    ResumeSkill, ResumeAward, ResumeDiagnosis, ResumeDiagnosisIssue,
)
from .job import JobTarget, JobSkillRequirement
from .interview import (
    InterviewPersona, TtsVoice, InterviewSession, InterviewPlanPoint,
    InterviewStageProgress, InterviewQuestion, InterviewAnswer,
    AnswerFillerWord, AnswerAnnotation,
)
from .report import (
    EvalDimension, EvaluationReport, ReportDimensionScore,
    ReportQuestionReview, AnswerReference, ReportMatchItem, ReportSuggestion,
)
from .growth import CapabilitySnapshot, ExportTask
from .content import QuestionBank, ExperiencePost, KnowledgeArticle
from .system import (
    AdminUser, PromptConfig, UserMessage, DataDeletionTask,
    AuditLog, SysDict, SysDictItem,
)

__all__ = [
    "Base", "TimestampMixin", "SoftDeleteMixin",
    "User", "UserAuth", "SmsVerifyCode", "UserConsent",
    "MembershipPlan", "UserSubscription", "UsageQuota", "OrderInfo", "PaymentRecord",
    "Resume", "ResumeEducation", "ResumeExperience", "ResumeProject",
    "ResumeSkill", "ResumeAward", "ResumeDiagnosis", "ResumeDiagnosisIssue",
    "JobTarget", "JobSkillRequirement",
    "InterviewPersona", "TtsVoice", "InterviewSession", "InterviewPlanPoint",
    "InterviewStageProgress", "InterviewQuestion", "InterviewAnswer",
    "AnswerFillerWord", "AnswerAnnotation",
    "EvalDimension", "EvaluationReport", "ReportDimensionScore",
    "ReportQuestionReview", "AnswerReference", "ReportMatchItem", "ReportSuggestion",
    "CapabilitySnapshot", "ExportTask",
    "QuestionBank", "ExperiencePost", "KnowledgeArticle",
    "AdminUser", "PromptConfig", "UserMessage", "DataDeletionTask",
    "AuditLog", "SysDict", "SysDictItem",
]
