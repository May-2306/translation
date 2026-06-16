@echo off
chcp 65001 >nul
title ThaiDub.AI — 中译泰视频配音平台

echo ╔════════════════════════════════════════════════╗
echo ║        ThaiDub.AI — 中译泰视频配音平台         ║
echo ╚════════════════════════════════════════════════╝
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python。请安装 Python 3.9+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Check .env
if not exist backend\.env (
    if exist backend\.env.example (
        echo [提示] 未找到 .env 文件，正在从 .env.example 创建...
        copy backend\.env.example backend\.env
        echo [!!!] 请编辑 backend\.env 文件，填入你的 OpenAI API Key
        echo [!!!] 然后重新运行此脚本
        pause
        exit /b 1
    )
)

REM Install dependencies
echo [1/3] 安装 Python 依赖...
pip install -r backend\requirements.txt
if %errorlevel% neq 0 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)

REM Check FFmpeg
echo [2/3] 检查 FFmpeg...
ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo [警告] 未检测到 FFmpeg。视频处理功能将不可用。
    echo 请下载 FFmpeg: https://ffmpeg.org/download.html
    echo 并将 ffmpeg.exe 所在目录添加到系统 PATH 中。
    echo.
)

REM Start server
echo [3/3] 启动服务器...
echo.
echo 🌐 访问地址: http://localhost:8000
echo 📖 API文档: http://localhost:8000/docs
echo.
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000

pause
