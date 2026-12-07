@echo off
chcp 936 >nul 2>&1
setlocal enabledelayedexpansion
title AI Mock Interview Launcher
cd /d "%~dp0"

set "BACKEND_DIR=%~dp0backend"
set "FRONTEND_DIR=%~dp0frontend"
set "BACKEND_PORT=8002"
set "FRONTEND_PORT=5173"

echo ============================================================
echo   AI 模拟面试助手 - 一键启动
echo ============================================================
echo.

REM ==================== 1. MySQL ====================
echo [1/4] 检查 MySQL 服务状态...
sc query MySQL80 2>nul | findstr /I "RUNNING" >nul 2>&1
if errorlevel 1 (
    echo [WARN] MySQL80 未运行，正在尝试启动...
    net start MySQL80 >nul 2>&1
    if errorlevel 1 (
        echo [WARN] MySQL80 自动启动失败，请手动确认该服务已启动
    ) else (
        echo [OK] MySQL80 已启动
    )
) else (
    echo [OK] MySQL80 正在运行
)

REM ==================== 2. 运行环境 ====================
echo.
echo [2/4] 检查运行环境...
python -c "import sys" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到可用的 Python，请先安装 Python 3.9+ 并加入 PATH
    pause
    exit /b 1
)
call npm.cmd --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到可用的 npm，请先安装 Node.js 18+ 并加入 PATH
    pause
    exit /b 1
)

if not exist "%BACKEND_DIR%\app\main.py" (
    echo [ERROR] 未找到后端入口文件 backend\app\main.py
    pause
    exit /b 1
)

if not exist "%FRONTEND_DIR%\node_modules" (
    echo [INFO] 首次运行，正在安装前端依赖（请耐心等待）...
    pushd "%FRONTEND_DIR%"
    call npm.cmd install --registry=https://registry.npmmirror.com
    if errorlevel 1 (
        echo [ERROR] 前端依赖安装失败，请检查网络后重试
        popd
        pause
        exit /b 1
    )
    popd
)
echo [OK] 运行环境正常

REM ==================== 3. 启动服务 ====================
echo.
echo [3/4] 启动服务...

set "BACKEND_UP=0"
set "FRONTEND_UP=0"

REM 后端：先看端口是否被占用，再校验是否为本项目后端（避免被其他程序占用时误判）
netstat -ano 2>nul | findstr "LISTENING" | findstr /C:":%BACKEND_PORT% " >nul 2>&1
if not errorlevel 1 (
    curl.exe -s -m 3 --noproxy "*" "http://127.0.0.1:%BACKEND_PORT%/health" 2>nul | findstr /C:"status" >nul 2>&1
    if not errorlevel 1 (
        set "BACKEND_UP=1"
    ) else (
        echo [ERROR] 端口 %BACKEND_PORT% 已被其他程序占用，且不是本项目后端服务
        echo         请关闭占用该端口的程序后重新运行本脚本
        echo         查看占用进程: netstat -ano ^| findstr ":%BACKEND_PORT%"
        pause
        exit /b 1
    )
)

netstat -ano 2>nul | findstr "LISTENING" | findstr /C:":%FRONTEND_PORT% " >nul 2>&1
if not errorlevel 1 set "FRONTEND_UP=1"

if "!BACKEND_UP!"=="0" (
    echo [INFO] 初始化数据库...
    pushd "%BACKEND_DIR%"
    python init_db.py >nul 2>&1
    popd
    echo [INFO] 启动后端服务（端口 %BACKEND_PORT%）...
    start "AI-Backend FastAPI :%BACKEND_PORT%" /d "%BACKEND_DIR%" cmd /k "python -m uvicorn app.main:app --host 0.0.0.0 --port %BACKEND_PORT%"
) else (
    echo [OK] 后端服务已在运行（端口 %BACKEND_PORT%），跳过启动
)

if "!FRONTEND_UP!"=="0" (
    echo [INFO] 启动前端服务（端口 %FRONTEND_PORT%）...
    start "AI-Frontend Vite :%FRONTEND_PORT%" /d "%FRONTEND_DIR%" cmd /k "npm.cmd run dev"
) else (
    echo [OK] 前端服务已在运行（端口 %FRONTEND_PORT%），跳过启动
)

REM ==================== 4. 等待就绪 ====================
echo.
echo [4/4] 等待服务就绪（最长 90 秒）...
set /a WAIT_SEC=0
:wait_ready
timeout /t 2 /nobreak >nul 2>&1
set /a WAIT_SEC+=2
set "BACKEND_READY=0"
set "FRONTEND_READY=0"
curl.exe -s -m 3 --noproxy "*" "http://127.0.0.1:%BACKEND_PORT%/health" 2>nul | findstr /C:"status" >nul 2>&1
if not errorlevel 1 set "BACKEND_READY=1"
netstat -ano 2>nul | findstr "LISTENING" | findstr /C:":%FRONTEND_PORT% " >nul 2>&1
if not errorlevel 1 set "FRONTEND_READY=1"
if "!BACKEND_READY!"=="1" if "!FRONTEND_READY!"=="1" goto ready
if %WAIT_SEC% GEQ 90 (
    echo.
    if "!BACKEND_READY!"=="0" echo [WARN] 后端服务未就绪，请查看后端命令行窗口的报错信息
    if "!FRONTEND_READY!"=="0" echo [WARN] 前端服务未就绪，请查看前端命令行窗口的报错信息
    pause
    exit /b 1
)
goto wait_ready

:ready
echo.
echo ============================================================
echo   启动完成！
echo.
echo   前端地址:   http://127.0.0.1:5173
echo   后端文档:   http://127.0.0.1:8002/docs
echo   管理员:     admin / admin123
echo   测试账号:   13700012345 / test123456
echo.
echo   注意: 本窗口可以关闭，但后端 / 前端命令行窗口需保持运行
echo ============================================================
echo.
start "" "http://127.0.0.1:5173"
pause
