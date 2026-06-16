#!/bin/bash
set -e

echo "╔════════════════════════════════════════════════╗"
echo "║        ThaiDub.AI — 中译泰视频配音平台         ║"
echo "╚════════════════════════════════════════════════╝"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到 Python3。请安装 Python 3.9+"
    exit 1
fi

# Check .env
if [ ! -f backend/.env ]; then
    if [ -f backend/.env.example ]; then
        echo "[提示] 未找到 .env 文件，正在从 .env.example 创建..."
        cp backend/.env.example backend/.env
        echo "[!!!] 请编辑 backend/.env 文件，填入你的 OpenAI API Key"
        echo "[!!!] 然后重新运行此脚本"
        exit 1
    fi
fi

# Install deps
echo "[1/3] 安装 Python 依赖..."
pip3 install -r backend/requirements.txt

# Check FFmpeg
echo "[2/3] 检查 FFmpeg..."
if ! command -v ffmpeg &> /dev/null; then
    echo "[警告] 未检测到 FFmpeg。视频处理功能将不可用。"
    echo "请安装: apt install ffmpeg 或 brew install ffmpeg"
fi

# Start
echo "[3/3] 启动服务器..."
echo ""
echo "🌐 访问地址: http://localhost:8000"
echo "📖 API文档: http://localhost:8000/docs"
echo ""
cd "$(dirname "$0")"
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
