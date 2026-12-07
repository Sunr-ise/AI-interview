from __future__ import annotations
from typing import Optional
"""内容中心服务"""
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.content import QuestionBank, ExperiencePost, KnowledgeArticle
from ..schemas.content import QuestionBankOut, ExperiencePostOut, KnowledgeArticleOut


async def list_questions(db: AsyncSession, job_title: Optional[str] = None,
                          stage: Optional[str] = None, difficulty: Optional[str] = None,
                          page: int = 1, page_size: int = 20) -> dict:
    stmt = select(QuestionBank).where(QuestionBank.status == 1)
    if job_title:
        stmt = stmt.where(or_(QuestionBank.job_title == job_title, QuestionBank.job_title == "通用"))
    if stage:
        stmt = stmt.where(QuestionBank.stage == stage)
    if difficulty:
        stmt = stmt.where(QuestionBank.difficulty == difficulty)
    stmt = stmt.order_by(QuestionBank.hot_score.desc(), QuestionBank.id.desc())
    total = (await db.execute(select(QuestionBank).where(stmt.whereclause))).scalars().all()
    rows = (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return {"total": len(total), "page": page, "page_size": page_size,
            "list": [QuestionBankOut(
                id=q.id, job_title=q.job_title, industry=q.industry, stage=q.stage,
                question_type=q.question_type, difficulty=q.difficulty,
                content=q.content, exam_point=q.exam_point, answer_hint=q.answer_hint,
                tags=q.tags, hot_score=q.hot_score,
            ) for q in rows]}


async def list_posts(db: AsyncSession, keyword: Optional[str] = None,
                      page: int = 1, page_size: int = 20) -> dict:
    stmt = select(ExperiencePost).where(ExperiencePost.status == 1)
    if keyword:
        stmt = stmt.where(or_(ExperiencePost.title.like(f"%{keyword}%"),
                              ExperiencePost.content.like(f"%{keyword}%")))
    stmt = stmt.order_by(ExperiencePost.published_at.desc())
    all_rows = (await db.execute(stmt)).scalars().all()
    rows = all_rows[(page - 1) * page_size: page * page_size]
    return {"total": len(all_rows), "page": page, "page_size": page_size,
            "list": [ExperiencePostOut(
                id=p.id, title=p.title, company_name=p.company_name,
                job_title=p.job_title, industry=p.industry, summary=p.summary,
                content=p.content, tags=p.tags, view_count=p.view_count,
                like_count=p.like_count, published_at=p.published_at,
            ) for p in rows]}


async def list_articles(db: AsyncSession, category: Optional[str] = None,
                          dimension: Optional[str] = None, keyword: Optional[str] = None,
                          page: int = 1, page_size: int = 20) -> dict:
    stmt = select(KnowledgeArticle).where(KnowledgeArticle.status == 1)
    if category:
        stmt = stmt.where(KnowledgeArticle.category == category)
    if dimension:
        stmt = stmt.where(KnowledgeArticle.dimension_code == dimension)
    if keyword:
        stmt = stmt.where(or_(KnowledgeArticle.title.like(f"%{keyword}%"),
                              KnowledgeArticle.content.like(f"%{keyword}%")))
    stmt = stmt.order_by(KnowledgeArticle.sort_no.desc(), KnowledgeArticle.published_at.desc())
    all_rows = (await db.execute(stmt)).scalars().all()
    rows = all_rows[(page - 1) * page_size: page * page_size]
    return {"total": len(all_rows), "page": page, "page_size": page_size,
            "list": [KnowledgeArticleOut(
                id=a.id, title=a.title, category=a.category,
                dimension_code=a.dimension_code, summary=a.summary,
                content=a.content, tags=a.tags, read_minutes=a.read_minutes,
                view_count=a.view_count, published_at=a.published_at,
            ) for a in rows]}
