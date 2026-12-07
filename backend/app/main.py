"""FastAPI 应用入口"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .exceptions import BizError
from .routers import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """生命周期：启动时初始化存储目录"""
    settings.storage_path  # 触发 mkdir
    yield


app = FastAPI(
    title="AI 模拟面试助手",
    description="C 端求职者的智能面试训练平台",
    version="1.1.1",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境请限定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件（上传文件访问）
uploads_path = settings.storage_path
app.mount(settings.STATIC_URL_PREFIX, StaticFiles(directory=str(uploads_path)), name="static")

# 路由
app.include_router(api_router, prefix="/api")


# 统一异常处理
@app.exception_handler(BizError)
async def biz_error_handler(request: Request, exc: BizError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.detail.get("message", ""), "data": None},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": f"服务器内部错误: {exc}", "data": None},
    )


@app.get("/")
async def root():
    return {"name": "AI 模拟面试助手 API", "version": "1.1.1", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok"}
