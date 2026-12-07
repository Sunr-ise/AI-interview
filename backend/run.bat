@echo off
chcp 936 >nul 2>&1
REM AI 模拟面试助手 - 后端启动脚本
cd /d "%~dp0"

REM 检查 .env 是否存在
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [INFO] 已从 .env.example 创建 .env，请按需修改
    )
)

REM 安装依赖
echo [INFO] 正在安装依赖...
pip install -r requirements.txt -q

REM 初始化数据库
echo [INFO] 正在初始化数据库...
python init_db.py

REM 启动服务
echo [INFO] 正在启动后端服务...
echo [INFO] 注意: 本环境请勿使用 --reload，热重载会导致服务异常退出
python -m uvicorn app.main:app --host 0.0.0.0 --port 8002
