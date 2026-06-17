#!/bin/bash
# Linux 应急响应工具 - 一键启动脚本

echo ""
echo "========================================="
echo "  🛡️  Linux 应急响应助手 "
echo "========================================="
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未检测到 python3，请先安装 Python"
    exit 1
fi

# 检查是否为 root
if [ "$EUID" -ne 0 ]; then
    echo "⚠️  建议以 root 权限运行，检测结果更全面"
    echo "   尝试自动提权..."
    echo ""
    sudo "$0" "$@"
    exit $?
fi

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# 检查前端是否已构建
if [ ! -f "backend/app/static/index.html" ]; then
    echo "📦 前端未构建，正在自动构建..."
    if command -v npm &> /dev/null; then
        cd frontend
        npm install
        npm run build
        cd ..
        echo "✅ 前端构建完成"
    else
        echo "⚠️  未检测到 npm，跳过前端构建"
        echo "   仅启动 API 服务，界面可能无法显示"
    fi
fi

echo ""
echo "   监听地址: http://127.0.0.1:8000"
echo "   按 Ctrl+C 退出"
echo ""
echo "========================================="
echo ""

# 自动安装依赖（如果缺少）
pip3 install -r requirements.txt -q 2>/dev/null

# 启动服务
python3 -c "
import sys
sys.path.insert(0, '.')
from backend.launcher import main
main()
"
