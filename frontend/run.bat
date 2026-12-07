@echo off
chcp 936 >nul 2>&1
REM AI 模拟面试助手 - 前端启动脚本
cd /d "%~dp0"

REM 检查 node_modules 是否存在
if not exist "node_modules" (
    echo [INFO] 正在安装依赖...
    call npm install --registry=https://registry.npmmirror.com
    if errorlevel 1 (
        echo [ERROR] npm install 失败，请检查 Node.js 环境
        pause
        exit /b 1
    )
)

REM 启动开发服务器
echo [INFO] 正在启动前端开发服务器...
echo [INFO] 后端服务需运行在 http://127.0.0.1:8002
echo [INFO] 前端访问地址 http://127.0.0.1:5173
call npm run dev
