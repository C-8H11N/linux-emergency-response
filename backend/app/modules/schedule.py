from __future__ import annotations

import os
import time
from pathlib import Path

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux

MODULE = "schedule"
DISPLAY = "计划任务与定时执行检测"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持计划任务分析"
        return result

    try:
        cron_jobs = []
        suspicious_jobs = []

        system_cron = "/etc/crontab"
        if Path(system_cron).exists():
            try:
                content = Path(system_cron).read_text()
                for line in content.splitlines():
                    line = line.strip()
                    if line and not line.startswith("#"):
                        cron_jobs.append(f"系统 crontab: {line}")
                        if "@reboot" in line or "curl" in line or "wget" in line:
                            suspicious_jobs.append(f"可疑系统任务: {line}")
            except:
                pass

        cron_dirs = [
            "/etc/cron.d/",
            "/etc/cron.hourly/",
            "/etc/cron.daily/",
            "/etc/cron.weekly/",
            "/etc/cron.monthly/",
        ]

        for cron_dir in cron_dirs:
            if Path(cron_dir).exists():
                try:
                    for item in os.listdir(cron_dir):
                        item_path = os.path.join(cron_dir, item)
                        if os.path.isfile(item_path) and not item.startswith("."):
                            cron_jobs.append(f"目录任务: {item_path}")
                            try:
                                content = Path(item_path).read_text().lower()
                                if "wget" in content or "curl" in content or "nc -e" in content:
                                    suspicious_jobs.append(f"可疑目录任务: {item_path}")
                            except:
                                pass
                except:
                    pass

        user_cron_dirs = ["/var/spool/cron/crontabs/", "/var/spool/cron/"]
        for user_cron_dir in user_cron_dirs:
            if Path(user_cron_dir).exists():
                try:
                    for item in os.listdir(user_cron_dir):
                        user_cron = os.path.join(user_cron_dir, item)
                        if os.path.isfile(user_cron):
                            cron_jobs.append(f"用户任务: {user_cron}")
                            try:
                                content = Path(user_cron).read_text()
                                for line in content.splitlines():
                                    if not line.startswith("#") and ("@reboot" in line or len(line.split()) >= 5):
                                        cron_jobs.append(f"  具体内容: {line[:80]}")
                            except:
                                pass
                except:
                    pass

        anacron_path = "/etc/anacrontab"
        if Path(anacron_path).exists():
            try:
                content = Path(anacron_path).read_text()
                for line in content.splitlines():
                    if line.strip() and not line.startswith("#") and not line.startswith("SHELL=") and not line.startswith("PATH="):
                        cron_jobs.append(f"anacron: {line}")
            except:
                pass

        result.data["total_cron_jobs"] = len(cron_jobs)

        if suspicious_jobs:
            result.findings.append(Finding(
                id=f"{MODULE}-suspicious",
                module=MODULE,
                title="发现可疑计划任务",
                severity=Severity.medium,
                summary=f"检测到 {len(suspicious_jobs)} 个可疑计划任务，可能包含后门",
                evidence=suspicious_jobs,
                recommendation="检查任务执行内容，删除可疑的定时任务",
                tags=["cron", "schedule", "backdoor"],
                confidence=0.75,
            ))

        result.summary = f"计划任务分析完成，共检测到 {len(cron_jobs)} 个任务，可疑 {len(suspicious_jobs)} 个"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"计划任务分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
