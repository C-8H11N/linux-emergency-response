from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from backend.app import __version__
from backend.app.case_bundle import build_case_bundle
from backend.app.config import APP_NAME, APP_VERSION, PORT
from backend.app.models import (
    HealthResponse,
    KillProcessRequest,
    KillProcessResponse,
    ScanStartRequest,
    ScanStatus,
    ThreatIntelUpdate,
)
from backend.app.modules.threat_intel import get_config, update_config
from backend.app.report import render_report
from backend.app.scanner import scanner
from backend.app.security import kill_process
from backend.app.session_security import LocalSessionMiddleware
from backend.app.utils.platform import get_hostname, get_ips, get_os_version, is_linux, is_root

app = FastAPI(title="Linux Emergency Response Tool API", version=__version__)
app.add_middleware(LocalSessionMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        ok=True,
        app="Linux 应急响应助手",
        version=__version__,
        platform="Linux",
        is_linux=is_linux(),
        is_root=is_root(),
        hostname=get_hostname(),
        ips=get_ips(),
        os_version=get_os_version(),
        threat_intel=get_config(),
    )


@app.get("/api/guide")
def get_guide():
    categories = [
        {
            "id": "intrusion",
            "title": "主机入侵排查",
            "description": "检测系统后门、Rootkit、可疑进程、持久化机制",
            "icon": "🔍",
            "modules": ["processes", "files", "persistence", "schedule", "accounts"],
            "steps": ["检查隐藏进程", "分析可疑文件", "排查持久化后门", "账户安全审计"],
        },
        {
            "id": "network",
            "title": "网络攻击排查",
            "description": "检测异常连接、端口监听、网络攻击痕迹",
            "icon": "🌐",
            "modules": ["network", "services"],
            "steps": ["网络连接分析", "异常端口排查", "防火墙检查"],
        },
        {
            "id": "forensics",
            "title": "日志溯源分析",
            "description": "入侵痕迹定位、攻击时间线还原",
            "icon": "📜",
            "modules": ["logs", "accounts"],
            "steps": ["登录日志分析", "系统事件排查", "操作历史审计"],
        },
        {
            "id": "performance",
            "title": "性能异常排查",
            "description": "挖矿程序、DDoS 肉鸡检测",
            "icon": "⚡",
            "modules": ["memory", "processes", "network"],
            "steps": ["CPU/内存占用分析", "网络连接异常检测", "挖矿特征识别"],
        },
    ]
    return {"categories": categories, "safe_notice": "所有分析均在本地完成，不泄露数据"}


@app.post("/api/scan/start", response_model=ScanStatus)
def start_scan(req: ScanStartRequest):
    return scanner.start_scan(req)


@app.get("/api/scan/status", response_model=ScanStatus)
def scan_status():
    return scanner.get_status()


@app.post("/api/scan/cancel", response_model=ScanStatus)
def cancel_scan():
    return scanner.cancel()


@app.get("/api/threat-intel/config")
def threat_intel_config_endpoint():
    return get_config().model_dump()


@app.post("/api/threat-intel/config")
def set_threat_intel(update: ThreatIntelUpdate):
    return update_config(update.mode, update.confirm_external).model_dump()


@app.post("/api/processes/kill", response_model=KillProcessResponse)
def kill_process_endpoint(req: KillProcessRequest):
    return kill_process(req)


@app.get("/api/report/html")
def get_report_html():
    html = render_report(scanner.get_status())
    filename = f"linux-er-report-{datetime.now():%Y%m%d-%H%M%S}.html"
    return HTMLResponse(
        html,
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:"},
    )


@app.get("/api/case/export")
def export_case_bundle():
    status = scanner.get_status()
    bundle = build_case_bundle(
        status,
        app_name=APP_NAME,
        app_version=APP_VERSION,
        host={"hostname": get_hostname(), "ips": get_ips(), "os_version": get_os_version(), "is_root": is_root()},
        report_html=render_report(status),
    )
    filename = f"linux-er-case-{datetime.now():%Y%m%d-%H%M%S}.zip"
    return Response(bundle, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# 静态文件托管
from pathlib import Path
from fastapi.responses import HTMLResponse

static_dir = Path(__file__).parent / "static"

if static_dir.exists() and (static_dir / "index.html").exists():
    # 挂载静态资源
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/", include_in_schema=False)
    def index():
        from fastapi.responses import FileResponse
        return FileResponse(static_dir / "index.html")
else:
    # 前端未构建时，显示简化页面 + 提示
    @app.get("/", include_in_schema=False)
    def index_no_frontend():
        return HTMLResponse(f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Linux 应急响应助手</title>
    <style>
        body {{ font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 40px 20px; display: flex; justify-content: center; align-items: center; min-height: 100vh; }}
        .card {{ background: linear-gradient(135deg, #1e293b, #0f172a); border-radius: 16px; padding: 48px; max-width: 600px; text-align: center; box-shadow: 0 25px 50px -12px rgba(0,0,0,0.5); border: 1px solid #334155; }}
        h1 {{ font-size: 32px; margin: 0 0 16px 0; background: linear-gradient(90deg, #22d3ee, #3b82f6); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        .warning {{ background: rgba(251, 191, 36, 0.1); border: 1px solid rgba(251, 191, 36, 0.3); border-radius: 12px; padding: 20px; margin: 24px 0; }}
        .code {{ background: #1e293b; border-radius: 8px; padding: 16px; font-family: monospace; text-align: left; margin: 16px 0; font-size: 13px; }}
        .btn {{ display: inline-block; margin-top: 24px; padding: 14px 32px; background: linear-gradient(90deg, #0891b2, #2563eb); color: white; text-decoration: none; border-radius: 12px; font-weight: 600; transition: transform 0.2s; }}
        .btn:hover {{ transform: translateY(-2px); }}
        .api {{ margin-top: 32px; padding-top: 24px; border-top: 1px solid #334155; }}
    </style>
</head>
<body>
    <div class="card">
        <h1>🛡️ Linux 应急响应助手</h1>
        <p style="color: #94a3b8; font-size: 18px;">后端 API 运行正常 ✓</p>

        <div class="warning">
            <p style="color: #fbbf24; margin: 0; font-weight: 600;">⚠️ 前端未构建</p>
            <p style="color: #fcd34d; margin: 8px 0 0 0; font-size: 14px;">前端界面尚未构建，当前仅 API 模式可用</p>
        </div>

        <p style="color: #94a3b8; text-align: left;">运行以下命令构建完整界面：</p>
        <div class="code">
            cd frontend<br>
            npm install<br>
            npm run build
        </div>

        <div class="api">
            <p style="color: #64748b; margin: 0 0 12px 0;">API 文档：</p>
            <a href="/docs" class="btn">📖 打开 Swagger API 文档</a>
        </div>
    </div>
</body>
</html>
        """, status_code=200)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=PORT)
