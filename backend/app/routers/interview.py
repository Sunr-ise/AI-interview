"""面试路由：人设/音色/创建场次/取详情/提交作答/结束/音频上传"""
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..deps import current_user
from ..exceptions import ok
from ..models.user import User
from ..schemas.interview import (
    CreateSessionIn, SessionOut, SubmitAnswerIn, NextQuestionOut,
)
from ..services import interview_service
from ..services.orchestration.engine import advance, submit_answer, finish_session_internal

router = APIRouter()


@router.get("/personas")
async def list_personas(db: AsyncSession = Depends(get_db)):
    """面试官人设列表"""
    return ok(await interview_service.list_personas(db))


@router.get("/voices")
async def list_voices(db: AsyncSession = Depends(get_db)):
    """音色列表"""
    return ok(await interview_service.list_voices(db))


@router.post("/sessions", response_model=SessionOut)
async def create_session(user: Annotated[User, Depends(current_user)],
                         data: CreateSessionIn,
                         db: AsyncSession = Depends(get_db)):
    """创建面试场次"""
    return await interview_service.create_session(db, user.id, data)


@router.get("/sessions/{session_id}", response_model=SessionOut)
async def get_session(session_id: int, user: Annotated[User, Depends(current_user)],
                      db: AsyncSession = Depends(get_db)):
    """获取场次详情（支持断线重连续面）"""
    return await interview_service.get_session(db, session_id, user.id)


@router.post("/sessions/{session_id}/next", response_model=NextQuestionOut)
async def next_question(session_id: int, user: Annotated[User, Depends(current_user)],
                        db: AsyncSession = Depends(get_db)):
    """推进到下一题（无作答，用于取首题或跳过）"""
    from ..models.interview import InterviewSession
    session = await db.get(InterviewSession, session_id)
    if not session or session.user_id != user.id:
        from ..exceptions import err_not_found
        raise err_not_found("面试场次不存在")
    return await advance(db, session_id)


@router.post("/sessions/{session_id}/answer", response_model=NextQuestionOut)
async def submit_answer_api(session_id: int, data: SubmitAnswerIn,
                            user: Annotated[User, Depends(current_user)],
                            db: AsyncSession = Depends(get_db),
                            background_tasks: BackgroundTasks = None):
    """提交作答 → 推进到下一题（或结束）"""
    from ..models.interview import InterviewSession
    session = await db.get(InterviewSession, session_id)
    if not session or session.user_id != user.id:
        from ..exceptions import err_not_found
        raise err_not_found("面试场次不存在")
    out = await submit_answer(
        db, session_id, data.question_id, data.transcript,
        data.input_mode, data.audio_url, data.audio_size,
        data.features.model_dump(),
    )
    # 若场次已结束 → 触发报告生成
    if out.action == "finish" and out.report_id:
        from ..services.report_service import generate_report
        background_tasks.add_task(_run_report, out.report_id)
    return out


async def _run_report(report_id: int):
    """后台生成报告"""
    from ..database import AsyncSessionLocal
    from ..services.report_service import generate_report
    async with AsyncSessionLocal() as db:
        await generate_report(db, report_id)


@router.post("/sessions/{session_id}/finish")
async def finish_session(session_id: int, user: Annotated[User, Depends(current_user)],
                         db: AsyncSession = Depends(get_db),
                         background_tasks: BackgroundTasks = None):
    """用户主动结束面试"""
    result = await interview_service.finish_session(db, session_id, user.id)
    if result.get("report_id"):
        from ..services.report_service import generate_report
        background_tasks.add_task(_run_report, result["report_id"])
    return ok(result)


@router.post("/sessions/{session_id}/audio")
async def upload_audio(session_id: int, user: Annotated[User, Depends(current_user)],
                       file: UploadFile = File(...),
                       question_id: int = Form(...),
                       chunk_index: int = Form(0)):
    """上传音频分片"""
    data = await file.read()
    result = await interview_service.save_audio_chunk(
        session_id, question_id, chunk_index, data
    )
    return ok(result)
