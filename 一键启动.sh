#!/bin/bash
# ==========================================
#  Linux 应急响应工具 - 超级一键启动脚本
#  自动修复 + 自动安装依赖 + 自动构建 + 启动
# ==========================================

set -e  # 出错时退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo ""
echo -e "${BLUE}=========================================${NC}"
echo -e "${BLUE}  🛡️  Linux 应急响应助手 - 一键启动 ${NC}"
echo -e "${BLUE}=========================================${NC}"
echo ""

# ==========================================
# 步骤 0: 进入正确目录
# ==========================================
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"
echo -e "${GREEN}📂 工作目录: $SCRIPT_DIR${NC}"

# ==========================================
# 步骤 1: 自动修复已知代码 bug
# ==========================================
echo ""
echo -e "${YELLOW}🔧 正在检查并修复代码...${NC}"

# 检查并修复 logs.py 的 f-string bug
LOGS_FILE="backend/app/modules/logs.py"
if grep -q 'f"{desc + "存在"' "$LOGS_FILE" 2>/dev/null; then
    echo -e "${YELLOW}  → 发现 logs.py 语法 bug，正在修复...${NC}"
    # 删除出错的那行
    sed -i '/result.errors.append(f"{desc + "存在")/d' "$LOGS_FILE"
    # 在正确位置插入正确代码
    sed -i '/existing_logs\[log_path\] = desc/a\                result.errors.append(f"{desc} 日志文件存在")' "$LOGS_FILE"
    echo -e "${GREEN}  ✓ logs.py 语法错误已修复${NC}"
else
    echo -e "${GREEN}  ✓ 代码检查通过${NC}"
fi

# 验证 Python 语法
if ! python3 -m py_compile backend/app/modules/logs.py 2>/dev/null; then
    echo -e "${RED}  ✗ logs.py 仍有语法错误，请手动检查${NC}"
    python3 -m py_compile backend/app/modules/logs.py
    exit 1
fi

# ==========================================
# 步骤 2: 安装 Python 依赖
# ==========================================
echo ""
echo -e "${YELLOW}📦 检查 Python 依赖...${NC}"

# 检查 pip 是否可用
if ! command -v pip3 &> /dev/null; then
    echo -e "${YELLOW}  → 正在安装 pip3...${NC}"
    sudo apt update -qq && sudo apt install -y -qq python3-pip
fi

# 检查并安装依赖
if python3 -c "import fastapi, uvicorn, pydantic, jinja2" 2>/dev/null; then
    echo -e "${GREEN}  ✓ Python 依赖已满足${NC}"
else
    echo -e "${YELLOW}  → 正在安装 Python 依赖...${NC}"
    pip3 install -r requirements.txt -q 2>&1 | tail -1
    echo -e "${GREEN}  ✓ Python 依赖安装完成${NC}"
fi

# ==========================================
# 步骤 3: 构建前端
# ==========================================
echo ""
echo -e "${YELLOW}🎨 检查前端...${NC}"

if [ -f "backend/app/static/index.html" ]; then
    echo -e "${GREEN}  ✓ 前端已构建${NC}"
else
    # 强制查找 npm（解决 sudo 后 PATH 问题）
    NPM_CMD=""
    if command -v npm &> /dev/null; then
        NPM_CMD="npm"
    elif [ -f "/usr/bin/npm" ]; then
        NPM_CMD="/usr/bin/npm"
    elif [ -f "/usr/local/bin/npm" ]; then
        NPM_CMD="/usr/local/bin/npm"
    fi

    if [ -n "$NPM_CMD" ]; then
        echo -e "${YELLOW}  → 正在构建前端...${NC}"
        cd frontend

        if [ ! -d "node_modules" ]; then
            echo -e "${YELLOW}    → 安装 npm 依赖（首次可能需要几分钟）...${NC}"
            $NPM_CMD install --registry https://registry.npmmirror.com 2>&1 | tail -3
        fi

        echo -e "${YELLOW}    → 构建生产版本...${NC}"
        $NPM_CMD run build 2>&1 | tail -5
        cd ..

        if [ -f "backend/app/static/index.html" ]; then
            echo -e "${GREEN}  ✓ 前端构建完成${NC}"
        else
            echo -e "${RED}  ✗ 前端构建失败，请手动执行:${NC}"
            echo -e "${RED}    cd frontend && npm install && npm run build${NC}"
        fi
    else
        echo -e "${YELLOW}  ⚠️  未检测到 npm，跳过前端构建${NC}"
        echo -e "${YELLOW}     仅 API 模式可用${NC}"
    fi
fi

# ==========================================
# 步骤 4: Root 权限检测（避免无限循环）
# ==========================================
echo ""
if [ "$EUID" -ne 0 ]; then
    echo -e "${YELLOW}🔑 建议以 root 权限运行，检测结果更全面${NC}"
    echo -e "${YELLOW}   正在请求 sudo 权限...${NC}"
    echo ""
    exec sudo "$0" "--skip-sudo-check"
    exit $?
fi

# ==========================================
# 步骤 5: 启动服务
# ==========================================
echo ""
echo -e "${BLUE}=========================================${NC}"
echo -e "${GREEN}  🚀 服务启动成功！${NC}"
echo -e "${GREEN}  📍 本机访问:  http://127.0.0.1:8000${NC}"
echo -e "${GREEN}  📍 局域网访问: http://$(hostname -I | awk '{print $1}'):8000${NC}"
echo -e "${GREEN}  📖 API 文档:   http://127.0.0.1:8000/docs${NC}"
echo -e "${BLUE}  ⏹️  按 Ctrl+C 停止服务${NC}"
echo -e "${BLUE}=========================================${NC}"
echo ""

# 自动打开浏览器（桌面环境）
if command -v xdg-open &> /dev/null; then
    (sleep 2 && xdg-open http://127.0.0.1:8000) &
fi

# 启动 FastAPI
python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
