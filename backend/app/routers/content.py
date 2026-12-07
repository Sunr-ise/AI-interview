"""内容中心路由：题库/面经/知识文章"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..exceptions import ok
from ..schemas.content import QuestionBankOut, ExperiencePostOut, KnowledgeArticleOut
from ..services import content_service

router = APIRouter()


@router.get("/questions")
async def list_questions(db: AsyncSession = Depends(get_db),
                        job_title: str = Query(None),
                        stage: str = Query(None),
                        difficulty: str = Query(None),
                        page: int = Query(1, ge=1),
                        page_size: int = Query(20, ge=1, le=100)):
    """题库列表"""
    return ok(await content_service.list_questions(db, job_title, stage, difficulty, page, page_size))


@router.get("/posts")
async def list_posts(db: AsyncSession = Depends(get_db),
                     keyword: str = Query(None),
                     page: int = Query(1, ge=1),
                     page_size: int = Query(20, ge=1, le=100)):
    """面经列表"""
    return ok(await content_service.list_posts(db, keyword, page, page_size))


@router.get("/articles")
async def list_articles(db: AsyncSession = Depends(get_db),
                        category: str = Query(None),
                        dimension: str = Query(None),
                        keyword: str = Query(None),
                        page: int = Query(1, ge=1),
                        page_size: int = Query(20, ge=1, le=100)):
    """知识文章列表"""
    return ok(await content_service.list_articles(db, category, dimension, keyword, page, page_size))
