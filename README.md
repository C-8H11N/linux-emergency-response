# 🛡️ Linux 应急响应助手

<div align="center">

  ![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)
  ![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
  ![Vue](https://img.shields.io/badge/Vue.js-3-4FC08D?style=for-the-badge&logo=vuedotjs&logoColor=white)
  ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
  ![License](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)

  <p>面向安全运维人员的 Linux 应急响应图形化工具</p>
  <p>双击运行后本地启动服务，提供一键扫描、风险可视化和 HTML 报告导出</p>

</div>

---

## ⚠️ 免责声明

**本工具仅用于授权的安全评估和应急响应。使用前请确保遵守当地法律法规。**

> 安全边界：服务强制监听 `127.0.0.1`，浏览器会建立随机 HttpOnly 本地会话。修改状态、终止进程和导出报告均校验会话及请求来源。威胁情报默认关闭，所有破坏性操作仍需用户显式确认。

---

## ✨ 功能特性

| 模块 | 功能说明 | 技术实现 |
|------|----------|----------|
| 🔍 **进程分析** | 隐藏 PID Rootkit 检测、可疑命令行识别、高 CPU/内存占用分析 | ps vs /proc 对比检测 |
| 🌐 **网络分析** | 异常连接检测、端口监听分析、防火墙状态检查 | ss/netstat 解析 |
| 👤 **账户安全** | UID 0 后门账户检测、空密码、sudo 权限审计 | /etc/passwd /etc/shadow 分析 |
| 📁 **文件痕迹** | 临时目录可执行文件、WebShell 查杀、SUID 特权文件、hosts 篡改检测 | 文件系统遍历 + 特征匹配 |
| 📜 **日志分析** | 登录失败爆破检测、OOM 事件、日志完整性检查 | last/lastb + dmesg |
| 🔌 **持久化检测** | rc.local、systemd 服务、crontab、bashrc 后门排查 | 多维度持久化检测 |
| ⚙️ **服务检查** | 异常服务检测、运行级别分析、守护进程审计 | systemctl/service 解析 |
| ⏰ **计划任务** | 用户/系统 crontab、@reboot 后门、异常定时任务 | /etc/cron.* + /var/spool/cron |
| 🧠 **内存分析** | 内存泄漏检测、系统负载异常、OOM Killer 日志分析 | /proc/meminfo + loadavg |
| 📊 **报告导出** | 一键导出完整 HTML 应急响应报告 | Jinja2 模板渲染 |
| 📦 **案件包导出** | 导出发现、报告、清单与 SHA-256 校验文件 | 统一案件格式 ZIP |

## 🎨 界面主题

支持 **4 种主题** 一键切换：

- 🌙 **深色** - 默认护眼模式
- ☀️ **浅色** - 适合明亮环境
- 🟪 **赛博** - 科技感紫色调
- 🎑 **柔和** - 低对比度舒适模式

---

## 🚀 快速开始

### ⭐ 方式一：一键启动（推荐）

```bash
chmod +x start.sh
./start.sh
```

脚本会自动：
- 检测并请求 root 权限
- 自动安装 Python 依赖
- 自动构建前端
- 启动服务并打开浏览器

---

### 📦 方式二：单文件可执行程序（类似 Windows EXE）

```bash
# 构建单文件
chmod +x scripts/build.sh
./scripts/build.sh

# 运行生成的单文件
sudo ./dist/linux-er
```

---

### 源码运行（开发调试）

```bash
# 1. 克隆仓库
git clone https://github.com/C-8H11N/linux-emergency-response.git
cd linux-emergency-response

# 2. 安装后端依赖
pip install -r requirements.txt

# 3. 启动后端
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# 4. 前端开发（可选）
cd frontend
npm install
npm run dev
```

浏览器自动打开：**http://127.0.0.1:8000**

---

## 🔧 遇到问题？

参见 **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** - 完整的故障排除指南，包含所有常见问题和解决方案。

---

### 推荐 Root 权限运行

```bash
sudo python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

> Root 权限可读取更多系统信息，检测更全面。

---

## 📦 构建可执行文件

### 方式一：一键构建

```bash
# 构建前端
cd frontend
npm install
npm run build

# 构建可执行文件
cd ..
pip install pyinstaller
pyinstaller --clean linux-er.spec
```

### 方式二：使用构建脚本

```bash
# Linux/Mac
chmod +x scripts/build.sh
./scripts/build.sh
```

生成的可执行文件位于：**dist/linux-er**

---

## 🔧 环境变量

```bash
# 更改监听端口
export LINUX_ER_PORT=8080

# 启用威胁情报（可选，默认关闭）
export LINUX_ER_ENABLE_EXTERNAL_INTEL=1
export LINUX_ER_VT_API_KEY=你的_VirusTotal_API_KEY
```

监听地址固定为本机回环地址，不支持通过环境变量开放到局域网。需要集中管理时，请使用独立的受认证 Agent/控制端架构，不要直接暴露此高权限 API。

---

## 🧪 开发与测试

```bash
pip install -r requirements-dev.txt
pytest -q
cd frontend && npm ci && npm run build
```

GitHub Actions 会执行后端测试、前端类型检查与生产构建，并检查启动脚本是否意外绑定公网地址。

扫描结束后点击“导出案件 ZIP”，可获得 `manifest.json`、`findings.json`、`report.html` 和 `checksums.sha256`。案件包采用 `security-case-bundle/1.0`，便于后续交给 LogSleuth 或统一调查 Agent 关联分析。

---

## 📊 使用截图

| 仪表盘 | 一键扫描 |
|--------|----------|
| 风险统计卡片 + ECharts 可视化 | 雷达扫描动画 + 实时进度 |
| **发现项详情** | **HTML 报告** |
| 严重程度排序 + 证据展示 + 处置建议 | 完整报告导出，支持打印 |

---

## 🤝 贡献指南

欢迎任何形式的贡献！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📝 更新日志

### v0.2.0
- 🔒 本地随机会话、Host/Origin 校验和回环地址强制绑定
- 🧾 Jinja2 自动转义报告、CSP 与长证据折叠
- 🧪 后端安全测试、前端锁文件和 GitHub Actions CI
- 🧬 跨平台统一证据元数据模型基础

### v0.1.0 (2026-06-16)
- ✅ 初始版本发布
- ✅ 9 个检测模块
- ✅ Vue3 + TailwindCSS + ECharts 现代化界面
- ✅ 4 套主题切换
- ✅ HTML 报告导出

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

<div align="center">

**如果觉得有用，请给个 ⭐ Star 支持一下！**

Made with ❤️ for the security community

</div>
