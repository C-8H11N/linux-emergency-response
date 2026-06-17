from __future__ import annotations

import time
from pathlib import Path

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux
from backend.app.utils.subprocesses import run_command

MODULE = "logs"
DISPLAY = "系统日志与入侵痕迹分析"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持日志分析"
        return result

    try:
        log_files = {
            "/var/log/auth.log": "认证日志",
            "/var/log/secure": "认证日志(RHEL)",
            "/var/log/messages": "系统日志",
            "/var/log/syslog": "系统日志(Debian)",
            "/var/log/btmp": "失败登录日志",
            "/var/log/wtmp": "登录会话日志",
            "/var/log/lastlog": "末次登录日志",
            "/var/log/audit/audit.log": "审计日志",
        }

        existing_logs = {}
        for log_path, desc in log_files.items():
            if Path(log_path).exists():
                existing_logs[log_path] = desc
                result.errors.append(f"{desc} 日志文件存在")

        if not existing_logs:
            result.findings.append(Finding(
                id=f"{MODULE}-no-logs",
                module=MODULE,
                title="系统日志文件不存在或被清空",
                severity=Severity.medium,
                summary="未找到常见系统日志文件，可能已被黑客清除",
                evidence=[],
                recommendation="检查 rsyslog 配置，确认日志记录服务正常运行",
                tags=["logs", "missing", "tampering"],
                confidence=0.8,
            ))

        for log_path in ["/var/log/auth.log", "/var/log/secure"]:
            if Path(log_path).exists():
                try:
                    content = Path(log_path).read_text(errors="ignore")
                    failed_count = content.lower().count("failed password")
                    if failed_count > 50:
                        result.findings.append(Finding(
                            id=f"{MODULE}-bruteforce",
                            module=MODULE,
                            title="发现大量登录失败记录",
                            severity=Severity.medium,
                            summary=f"检测到 {failed_count} 次登录失败，可能存在暴力破解攻击",
                            evidence=[f"最近失败次数: {failed_count}"],
                            recommendation="检查来源 IP，配置 fail2ban 进行防护",
                            tags=["logs", "bruteforce", "login"],
                            confidence=0.8,
                        ))
                    break
                except:
                    pass

        journal_result = run_command(["journalctl", "--since", "24 hours ago", "-p", "err..alert", "-n", "50"], timeout=10)
        if journal_result.ok and journal_result.stdout.strip():
            result.data["recent_errors"] = journal_result.stdout.splitlines()[:50]

        dmesg_result = run_command(["dmesg", "-T", "-l", "err,warn"], timeout=10)
        if dmesg_result.ok and dmesg_result.stdout.strip():
            result.data["dmesg_errors"] = dmesg_result.stdout.splitlines()[:30]

        utmp_result = run_command(["last", "-n", "30"], timeout=5)
        if utmp_result.ok:
            result.data["recent_logins"] = utmp_result.stdout.splitlines()[:30]

        result.summary = f"日志分析完成，检查了 {len(existing_logs)} 个日志文件"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"日志分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
