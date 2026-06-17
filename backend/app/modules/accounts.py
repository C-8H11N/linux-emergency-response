from __future__ import annotations

import time
from pathlib import Path

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux
from backend.app.utils.subprocesses import run_command

MODULE = "accounts"
DISPLAY = "账户安全与权限检查"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持账户分析"
        return result

    try:
        passwd_path = Path("/etc/passwd")
        shadow_path = Path("/etc/shadow")

        if passwd_path.exists():
            passwd_stat = passwd_path.stat()
            passwd_content = passwd_path.read_text()

            if oct(passwd_stat.st_mode)[-3:] != "644":
                result.findings.append(Finding(
                    id=f"{MODULE}-passwd-perm",
                    module=MODULE,
                    title="/etc/passwd 权限异常",
                    severity=Severity.medium,
                    summary=f"passwd 文件权限为 {oct(passwd_stat.st_mode)[-3:]}，应为 644",
                    evidence=[f"当前权限: {oct(passwd_stat.st_mode)[-3:]}"],
                    recommendation="执行 chmod 644 /etc/passwd 修复权限",
                    tags=["account", "permission", "passwd"],
                    confidence=0.95,
                ))

            uid0_users = []
            for line in passwd_content.splitlines():
                if not line.startswith("#") and ":x:0:" in line:
                    parts = line.split(":")
                    if len(parts) >= 1 and parts[0] != "root":
                        uid0_users.append(line)

            if uid0_users:
                result.findings.append(Finding(
                    id=f"{MODULE}-uid0",
                    module=MODULE,
                    title="发现非 root 的 UID 0 特权账号",
                    severity=Severity.critical,
                    summary=f"检测到 {len(uid0_users)} 个 UID=0 的非 root 账号，极可能为后门账号",
                    evidence=uid0_users,
                    recommendation="立即删除可疑账号或修改 UID，检查账号创建时间和来源",
                    tags=["account", "backdoor", "uid0"],
                    confidence=0.99,
                ))

            no_password_users = []
            for line in passwd_content.splitlines():
                if not line.startswith("#") and "::" in line:
                    parts = line.split(":")
                    if len(parts) >= 2 and parts[1] == "":
                        no_password_users.append(line)

            if no_password_users:
                result.findings.append(Finding(
                    id=f"{MODULE}-no-passwd",
                    module=MODULE,
                    title="发现无密码账号",
                    severity=Severity.critical,
                    summary=f"检测到 {len(no_password_users)} 个无密码账号",
                    evidence=no_password_users,
                    recommendation="为账号设置强密码或禁用该账号",
                    tags=["account", "password", "risk"],
                    confidence=0.95,
                ))

        if shadow_path.exists():
            shadow_stat = shadow_path.stat()
            if oct(shadow_stat.st_mode)[-3:] not in ["000", "400", "600"]:
                result.findings.append(Finding(
                    id=f"{MODULE}-shadow-perm",
                    module=MODULE,
                    title="/etc/shadow 权限异常",
                    severity=Severity.high,
                    summary=f"shadow 文件权限为 {oct(shadow_stat.st_mode)[-3:]}，应为 000 或 600",
                    evidence=[f"当前权限: {oct(shadow_stat.st_mode)[-3:]}"],
                    recommendation="执行 chmod 600 /etc/shadow 修复权限",
                    tags=["account", "permission", "shadow"],
                    confidence=0.95,
                ))

        w_result = run_command(["w"], timeout=5)
        if w_result.ok:
            logged_in = w_result.stdout.strip().splitlines()
            if len(logged_in) > 1:
                result.data["logged_in_users"] = logged_in[1:]

        last_result = run_command(["last", "-n", "20"], timeout=5)
        if last_result.ok:
            result.data["recent_logins"] = last_result.stdout.splitlines()[:20]

        lastb_result = run_command(["lastb", "-n", "20"], timeout=5)
        if lastb_result.ok and lastb_result.stdout.strip():
            failed_lines = lastb_result.stdout.splitlines()
            if len(failed_lines) > 5:
                result.findings.append(Finding(
                    id=f"{MODULE}-bruteforce",
                    module=MODULE,
                    title="发现大量登录失败记录",
                    severity=Severity.medium,
                    summary=f"检测到 {len(failed_lines)} 条登录失败记录，可能正在遭受暴力破解",
                    evidence=failed_lines[:10],
                    recommendation="检查是否有异常 IP 登录，配置 fail2ban 防护",
                    tags=["account", "bruteforce", "login"],
                    confidence=0.7,
                ))

        result.summary = f"账户安全检查完成，发现 {len(result.findings)} 项风险"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"账户分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
