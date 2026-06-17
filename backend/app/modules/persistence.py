from __future__ import annotations

import os
import time
from pathlib import Path

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux
from backend.app.utils.subprocesses import run_command

MODULE = "persistence"
DISPLAY = "持久化后门检测"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持持久化分析"
        return result

    try:
        persistence_items = []

        rc_local_paths = ["/etc/rc.local", "/etc/rc.d/rc.local"]
        for rc_path in rc_local_paths:
            if Path(rc_path).exists():
                try:
                    content = Path(rc_path).read_text()
                    suspicious_patterns = ["wget", "curl", "nc -e", "bash -i", "python", "perl", "nc -l"]
                    for pattern in suspicious_patterns:
                        if pattern in content:
                            persistence_items.append(f"rc.local 可疑内容: {pattern} in {rc_path}")
                except:
                    pass

        systemd_paths = ["/etc/systemd/system/", "/usr/lib/systemd/system/"]
        suspicious_services = []
        for systemd_path in systemd_paths:
            if Path(systemd_path).exists():
                try:
                    items = os.listdir(systemd_path)
                    for item in items:
                        suspicious_services.append(item)
                except:
                    pass
        result.data["systemd_services_count"] = len(suspicious_services)

        profile_paths = ["/etc/profile", "/etc/bash.bashrc", "/root/.bashrc", "/root/.bash_profile", "/root/.profile"]
        for profile_path in profile_paths:
            if Path(profile_path).exists():
                try:
                    content = Path(profile_path).read_text()
                    if "@reboot" in content or "@weekly" in content or "@daily" in content:
                        persistence_items.append(f"Profile 包含计划任务: {profile_path}")
                except:
                    pass

        crontab_suspicious = []
        crontab_paths = ["/etc/crontab"]
        cron_dirs = ["/var/spool/cron/crontabs/", "/var/spool/cron/", "/etc/cron.d/"]
        for cron_path in crontab_paths:
            if Path(cron_path).exists() and Path(cron_path).is_file():
                try:
                    content = Path(cron_path).read_text()
                    if "@reboot" in content:
                        crontab_suspicious.append(f"{cron_path} 包含 @reboot 持久化")
                except:
                    pass
        for cron_dir in cron_dirs:
            if Path(cron_dir).exists() and Path(cron_dir).is_dir():
                try:
                    for item in os.listdir(cron_dir):
                        crontab_suspicious.append(f"用户 crontab: {cron_dir}{item}")
                except:
                    pass
        result.data["crontab_count"] = len(crontab_suspicious)

        ssh_key_paths = ["/root/.ssh/authorized_keys"]
        for key_path in ssh_key_paths:
            if Path(key_path).exists():
                try:
                    content = Path(key_path).read_text().strip()
                    if content and len(content.splitlines()) > 0:
                        persistence_items.append(f"SSH 公钥存在: {key_path} ({len(content.splitlines())} 个)")
                except:
                    pass

        if persistence_items:
            result.findings.append(Finding(
                id=f"{MODULE}-items",
                module=MODULE,
                title="发现持久化后门项",
                severity=Severity.high,
                summary=f"检测到 {len(persistence_items)} 个持久化项，需要人工核验是否为恶意",
                evidence=persistence_items[:30],
                recommendation="逐项检查确认是否为黑客留后门，删除可疑项",
                tags=["persistence", "backdoor", "rc.local"],
                confidence=0.7,
            ))

        result.summary = f"持久化分析完成，检测到 {len(persistence_items)} 个可疑项"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"持久化分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
