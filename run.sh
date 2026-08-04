#!/bin/bash
# Linux 应急响应工具 - 超级一键启动脚本
# 自动修复 bug + 安装依赖 + 构建前端 + 启动服务

set -e

echo ""
echo "========================================="
echo "  🛡️  Linux 应急响应助手 - 一键启动 "
echo "========================================="
echo ""

# 进入脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# ==========================================
# 🔧 第一步：自动修复已知 bug
# ==========================================
echo "🔧 正在检查代码..."

# 修复 logs.py f-string bug
if grep -q 'f"{desc + "存在"' backend/app/modules/logs.py 2>/dev/null; then
    echo "  → 发现 logs.py 语法 bug，正在自动修复..."
    sed -i 's/        result.errors.append(f"{desc + "存在")/                result.errors.append(f"{desc} 日志文件存在")/' backend/app/modules/logs.py
    echo "  ✓ 已修复 logs.py 语法错误"
else
    echo "  ✓ 代码检查通过"
fi

# ==========================================
# 📦 第二步：安装 Python 依赖
# ==========================================
echo ""
echo "📦 检查 Python 依赖..."
if ! python3 -c "import fastapi, uvicorn, pydantic, jinja2" 2>/dev/null; then
    echo "  → 正在安装依赖..."
    pip3 install -r requirements.txt -q
    echo "  ✓ Python 依赖安装完成"
else
    echo "  ✓ 依赖已满足"
fi

# ==========================================
# 🎨 第三步：构建前端（如果需要）
# ==========================================
echo ""
echo "🎨 检查前端..."
if [ ! -f "backend/app/static/index.html" ]; then
    if command -v npm &> /dev/null; then
        echo "  → 正在构建前端..."
        cd frontend
        npm install -q 2>/dev/null
        npm run build -q 2>/dev/null
        cd ..
        echo "  ✓ 前端构建完成"
    else
        echo "  ⚠️  未检测到 npm，跳过前端构建"
        echo "     仅 API 模式可用"
    fi
else
    echo "  ✓ 前端已构建"
fi

# ==========================================
# 🔑 第四步：Root 权限检测与提权
# ==========================================
echo ""
if [ "$EUID" -ne 0 ]; then
    echo "🔑 建议以 root 权限运行，检测结果更全面"
    echo "   正在自动提权..."
    echo ""
    sudo "$0" "--no-sudo"
    exit $?
fi

# ==========================================
# 🚀 第五步：启动服务
# ==========================================
echo "========================================="
echo "  🚀 服务启动中..."
echo "  📍 监听地址: http://127.0.0.1:8000"
echo "  📍 本地访问: http://127.0.0.1:8000"
echo "  ⏹️  按 Ctrl+C 停止服务"
echo "========================================="
echo ""

# 尝试自动打开浏览器（桌面环境）
if command -v xdg-open &> /dev/null; then
    (sleep 2 && xdg-open http://127.0.0.1:8000) &
fi

# 启动 FastAPI
python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
