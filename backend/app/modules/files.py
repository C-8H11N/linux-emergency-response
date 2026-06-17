from __future__ import annotations

import os
import time
from pathlib import Path

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux

MODULE = "files"
DISPLAY = "文件痕迹与后门检测"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持文件分析"
        return result

    try:
        suspicious_files = []

        temp_dirs = ["/tmp", "/var/tmp", "/dev/shm"]
        for temp_dir in temp_dirs:
            try:
                for item in os.listdir(temp_dir):
                    item_path = os.path.join(temp_dir, item)
                    if os.path.isfile(item_path):
                        stat = os.stat(item_path)
                        if stat.st_mode & 0o111:
                            suspicious_files.append(f"临时目录可执行文件: {item_path}")
                        if item.lower().endswith((".php", ".jsp", ".asp", ".sh", ".py", ".elf")):
                            suspicious_files.append(f"临时目录脚本文件: {item_path}")
            except:
                pass

        web_dirs = ["/var/www", "/usr/share/nginx", "/usr/local/apache2", "/home"]
        webshell_patterns = [
            "eval(", "assert(", "system(", "shell_exec(", "exec(", "passthru(",
            "base64_decode(", "gzinflate(", "str_rot13(", "@$_",
            "wso webshell", "webshell", "backdoor",
        ]

        for web_dir in web_dirs:
            try:
                for root, dirs, files in os.walk(web_dir):
                    for file in files:
                        if file.endswith((".php", ".jsp", ".asp", ".aspx")):
                            try:
                                filepath = os.path.join(root, file)
                                with open(filepath, "r", errors="ignore") as f:
                                    content = f.read(50000)
                                    content_lower = content.lower()
                                    matches = [p for p in webshell_patterns if p.lower() in content_lower]
                                    if len(matches) >= 2:
                                        suspicious_files.append(f"疑似 Webshell: {filepath} (特征: {', '.join(matches[:3])})")
                            except:
                                pass
                    if len(suspicious_files) > 50:
                        break
            except:
                pass

        suid_files = []
        for bin_dir in ["/bin", "/sbin", "/usr/bin", "/usr/sbin", "/usr/local/bin"]:
            try:
                for item in os.listdir(bin_dir):
                    item_path = os.path.join(bin_dir, item)
                    if os.path.isfile(item_path):
                        stat = os.stat(item_path)
                        if stat.st_mode & 0o4000:
                            suid_files.append(item_path)
            except:
                pass

        known_suid = ["passwd", "su", "sudo", "chsh", "chfn", "mount", "umount", "ping", "crontab"]
        unknown_suid = []
        for sf in suid_files:
            if not any(kn in sf for kn in known_suid):
                unknown_suid.append(sf)

        if unknown_suid:
            result.findings.append(Finding(
                id=f"{MODULE}-suid",
                module=MODULE,
                title="发现可疑 SUID 特权文件",
                severity=Severity.high,
                summary=f"检测到 {len(unknown_suid)} 个不在白名单中的 SUID 文件",
                evidence=unknown_suid[:20],
                recommendation="检查 SUID 文件来源，移除不必要的 SUID 权限",
                tags=["file", "suid", "privilege"],
                confidence=0.85,
            ))

        if suspicious_files:
            result.findings.append(Finding(
                id=f"{MODULE}-suspicious-files",
                module=MODULE,
                title="发现可疑文件",
                severity=Severity.high,
                summary=f"检测到 {len(suspicious_files)} 个可疑文件",
                evidence=suspicious_files[:30],
                recommendation="对可疑文件进行人工分析，确认为后门后立即删除",
                tags=["file", "webshell", "backdoor"],
                confidence=0.8,
            ))

        hosts_path = Path("/etc/hosts")
        if hosts_path.exists():
            hosts_content = hosts_path.read_text()
            suspicious_hosts = []
            for line in hosts_content.splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    if "127.0.0.1" not in line and "::1" not in line:
                        suspicious_hosts.append(line)
            if len(suspicious_hosts) > 10:
                result.findings.append(Finding(
                    id=f"{MODULE}-hosts",
                    module=MODULE,
                    title="/etc/hosts 存在大量异常域名绑定",
                    severity=Severity.medium,
                    summary=f"检测到 {len(suspicious_hosts)} 条非标准 hosts 记录",
                    evidence=suspicious_hosts[:15],
                    recommendation="检查是否为恶意软件篡改的 hosts 记录",
                    tags=["file", "hosts", "tampering"],
                    confidence=0.6,
                ))

        result.data["suspicious_count"] = len(suspicious_files)
        result.data["suid_count"] = len(suid_files)
        result.summary = f"文件分析完成，可疑文件 {len(suspicious_files)} 个，SUID 特权文件 {len(suid_files)} 个"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"文件分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
