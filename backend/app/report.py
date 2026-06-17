from __future__ import annotations

from datetime import datetime

from backend.app.models import ScanStatus


def render_report(scan_status: ScanStatus) -> str:
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    critical_count = sum(1 for f in scan_status.findings if f.severity == "critical")
    high_count = sum(1 for f in scan_status.findings if f.severity == "high")
    medium_count = sum(1 for f in scan_status.findings if f.severity == "medium")
    low_count = sum(1 for f in scan_status.findings if f.severity == "low")
    info_count = sum(1 for f in scan_status.findings if f.severity == "info")

    risk_level = "低风险"
    if critical_count > 0 or high_count > 3:
        risk_level = "严重风险"
    elif high_count > 0 or medium_count > 5:
        risk_level = "中等风险"

    findings_html = ""
    for finding in sorted(scan_status.findings, key=lambda f: ["critical", "high", "medium", "low", "info"].index(f.severity)):
        severity_colors = {
            "critical": "#dc2626",
            "high": "#ea580c",
            "medium": "#ca8a04",
            "low": "#2563eb",
            "info": "#0891b2",
        }
        color = severity_colors.get(finding.severity, "#64748b")
        evidence_html = "".join([f"<div style='padding:4px 8px; background:#1e293b; border-radius:4px; margin:2px 0; font-family:monospace; font-size:12px;'>{e}</div>" for e in finding.evidence])

        findings_html += f"""
<div style="margin-bottom:16px; padding:16px; border-left:4px solid {color}; background:#0f172a; border-radius:0 8px 8px 0;">
    <h3 style="margin:0 0 8px 0; color:#e2e8f0;">[{finding.severity.upper()}] {finding.title}</h3>
    <p style="margin:0 0 8px 0; color:#94a3b8;">{finding.summary}</p>
    <div style="margin:8px 0;">
        <div style="color:#94a3b8; font-size:12px; margin-bottom:4px;">证据:</div>
        {evidence_html}
    </div>
    <div style="margin-top:12px; padding:8px; background:#15803d20; border-radius:4px;">
        <div style="color:#4ade80; font-size:13px;">处置建议: {finding.recommendation}</div>
    </div>
</div>
"""

    modules_html = ""
    for mr in scan_status.modules:
        status_color = "#22c55e" if mr.status == "done" else "#ef4444" if mr.status == "error" else "#64748b"
        modules_html += f"""
<tr>
    <td style="padding:8px 12px; border:1px solid #334155;">{mr.display_name}</td>
    <td style="padding:8px 12px; border:1px solid #334155; color:{status_color};">{mr.status}</td>
    <td style="padding:8px 12px; border:1px solid #334155;">{len(mr.findings)}</td>
    <td style="padding:8px 12px; border:1px solid #334155;">{mr.duration_ms}ms</td>
</tr>
"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Linux 应急响应报告 - {generated_at}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #020617; color: #e2e8f0; margin: 0; padding: 20px; }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        .header {{ background: linear-gradient(135deg, #1e3a8a, #0ea5e9); padding: 24px; border-radius: 12px; margin-bottom: 24px; }}
        .h1 {{ font-size: 28px; font-weight: bold; margin: 0 0 8px 0; }}
        .subtitle {{ color: #93c5fd; margin: 0; }}
        .stats {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 24px 0; }}
        .stat {{ padding: 16px; border-radius: 8px; text-align: center; }}
        .stat.critical {{ background: #dc262620; border: 1px solid #dc262650; }}
        .stat.high {{ background: #ea580c20; border: 1px solid #ea580c50; }}
        .stat.medium {{ background: #ca8a0420; border: 1px solid #ca8a0450; }}
        .stat.low {{ background: #2563eb20; border: 1px solid #2563eb50; }}
        .stat.info {{ background: #0891b220; border: 1px solid #0891b250; }}
        .stat-value {{ font-size: 32px; font-weight: bold; }}
        .stat-label {{ font-size: 12px; opacity: 0.8; }}
        .risk-badge {{ display: inline-block; padding: 8px 16px; background: #dc2626; border-radius: 20px; font-weight: bold; margin: 16px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
        th {{ background: #1e293b; padding: 10px 12px; text-align: left; border: 1px solid #334155; }}
        .section {{ margin: 24px 0; }}
        .section-title {{ font-size: 20px; font-weight: bold; margin: 0 0 16px 0; padding-bottom: 8px; border-bottom: 2px solid #0ea5e9; }}
        .footer {{ margin-top: 48px; padding-top: 24px; border-top: 1px solid #334155; text-align: center; color: #64748b; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 class="h1">🛡️ Linux 应急响应报告</h1>
            <p class="subtitle">生成时间: {generated_at}</p>
            <div class="risk-badge">风险评级: {risk_level}</div>
        </div>

        <div class="section">
            <h2 class="section-title">📊 风险统计</h2>
            <div class="stats">
                <div class="stat critical"><div class="stat-value">{critical_count}</div><div class="stat-label">严重</div></div>
                <div class="stat high"><div class="stat-value">{high_count}</div><div class="stat-label">高危</div></div>
                <div class="stat medium"><div class="stat-value">{medium_count}</div><div class="stat-label">中危</div></div>
                <div class="stat low"><div class="stat-value">{low_count}</div><div class="stat-label">低危</div></div>
                <div class="stat info"><div class="stat-value">{info_count}</div><div class="stat-label">信息</div></div>
            </div>
        </div>

        <div class="section">
            <h2 class="section-title">📦 扫描模块汇总</h2>
            <table>
                <thead><tr><th>模块名称</th><th>状态</th><th>发现项</th><th>耗时</th></tr></thead>
                <tbody>{modules_html}</tbody>
            </table>
        </div>

        <div class="section">
            <h2 class="section-title">🔥 安全发现项</h2>
            {findings_html if findings_html else "<p style='color:#94a3b8; text-align:center; padding:40px;'>未发现安全问题</p>"}
        </div>

        <div class="footer">
            <p>Linux Emergency Response Tool - 仅供授权安全评估使用</p>
            <p>报告生成时间: {generated_at}</p>
        </div>
    </div>
</body>
</html>
"""

    return html
