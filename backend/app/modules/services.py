from __future__ import annotations

import time

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux
from backend.app.utils.subprocesses import run_command

MODULE = "services"
DISPLAY = "系统服务与运行级别检查"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持服务分析"
        return result

    try:
        systemctl_result = run_command(["systemctl", "list-units", "--type=service", "--state=running"], timeout=10)
        running_services = []
        if systemctl_result.ok:
            for line in systemctl_result.stdout.splitlines()[1:]:
                if ".service" in line:
                    running_services.append(line.split()[0])
        else:
            service_result = run_command(["service", "--status-all"], timeout=10)
            if service_result.ok:
                for line in service_result.stdout.splitlines():
                    if "[ + ]" in line:
                        running_services.append(line.strip())

        suspicious_services = []
        high_risk_services = ["telnet", "rsh", "rexec", "tftp", "shell", "login"]
        for service in running_services:
            service_lower = service.lower()
            for risk in high_risk_services:
                if risk in service_lower:
                    suspicious_services.append(f"高风险服务: {service}")

        if suspicious_services:
            result.findings.append(Finding(
                id=f"{MODULE}-risky",
                module=MODULE,
                title="发现高风险运行服务",
                severity=Severity.high,
                summary=f"检测到 {len(suspicious_services)} 个不安全的服务正在运行",
                evidence=suspicious_services,
                recommendation="立即停用不必要的高风险服务，改用安全替代方案（如用 SSH 替代 telnet）",
                tags=["service", "risky", "telnet"],
                confidence=0.9,
            ))

        runlevel_result = run_command(["who", "-r"], timeout=5)
        result.data["runlevel"] = runlevel_result.stdout.strip() if runlevel_result.ok else "unknown"

        firewall_status = "未检测到防火墙"
        for fw in ["ufw status", "firewall-cmd --state", "iptables -L -n"]:
            fw_result = run_command(fw.split(), timeout=5)
            if fw_result.ok and len(fw_result.stdout.strip()) > 100:
                firewall_status = f"检测到: {fw.split()[0]}"
                break
        result.data["firewall"] = firewall_status

        if "未检测到" in firewall_status:
            result.findings.append(Finding(
                id=f"{MODULE}-no-firewall",
                module=MODULE,
                title="未检测到活动防火墙",
                severity=Severity.medium,
                summary="系统可能未配置防火墙，存在网络攻击风险",
                evidence=[firewall_status],
                recommendation="配置 iptables/ufw/firewalld 防火墙规则",
                tags=["service", "firewall", "network"],
                confidence=0.7,
            ))

        result.data["running_count"] = len(running_services)
        result.summary = f"服务分析完成，运行服务 {len(running_services)} 个，高风险 {len(suspicious_services)} 个"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"服务分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
