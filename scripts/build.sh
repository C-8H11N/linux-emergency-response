#!/bin/bash
# Linux 应急响应工具 - 一键构建脚本

set -e

echo "========================================="
echo "  🛡️  Linux 应急响应工具 - 构建脚本"
echo "========================================="
echo ""

# 检查 Node.js
if ! command -v npm &> /dev/null; then
    echo "❌ 未检测到 npm，请先安装 Node.js"
    exit 1
fi

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未检测到 python3"
    exit 1
fi

echo "📦 正在构建前端..."
cd frontend
npm install
npm run build
cd ..

echo ""
echo "✅ 前端构建完成"
echo ""

echo "🐍 正在安装 Python 依赖..."
pip3 install -r requirements.txt
pip3 install pyinstaller

echo ""
echo "📦 正在打包单文件..."
pyinstaller --clean linux-er.spec

echo ""
echo "========================================="
echo "  ✅ 构建完成！"
echo "  可执行文件位置: dist/linux-er"
echo ""
echo "  使用方法:"
echo "    sudo ./dist/linux-er"
echo "========================================="
