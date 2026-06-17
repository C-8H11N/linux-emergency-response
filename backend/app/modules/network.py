from __future__ import annotations

import time
from collections import Counter

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux
from backend.app.utils.subprocesses import run_command

MODULE = "network"
DISPLAY = "网络连接与端口分析"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持网络分析"
        return result

    try:
        ss_result = run_command(["ss", "-tulnpa"], timeout=15)
        if not ss_result.ok:
            ss_result = run_command(["netstat", "-tulnpa"], timeout=15)

        connections = []
        suspicious_connections = []

        if ss_result.ok:
            for line in ss_result.stdout.splitlines():
                if "LISTEN" in line or "ESTAB" in line:
                    connections.append(line)

                    parts = line.split()

                    suspicious_ports = ["31337", "4444", "5555", "6666", "7777", "8888", "9999", "1337"]
                    for port in suspicious_ports:
                        if f":{port}" in line:
                            suspicious_connections.append(f"可疑端口监听: {line}")

                    if "0.0.0.0:*" in line or ":::*" in line:
                        suspicious_connections.append(f"全端口监听 (可能是端口扫描): {line}")

        if suspicious_connections:
            result.findings.append(Finding(
                id=f"{MODULE}-suspicious",
                module=MODULE,
                title="发现可疑网络连接",
                severity=Severity.high,
                summary=f"检测到 {len(suspicious_connections)} 个可疑网络连接",
                evidence=suspicious_connections[:20],
                recommendation="使用 iptables 阻断可疑连接，检查进程对应的二进制文件",
                tags=["network", "suspicious", "connection"],
                confidence=0.8,
            ))

        foreign_ips = []
        for line in connections:
            parts = line.split()
            for part in parts:
                if ":" in part and "." in part:
                    ip = part.split(":")[0]
                    if not ip.startswith("127.") and not ip.startswith("192.168.") and not ip.startswith("10."):
                        foreign_ips.append(ip)

        if foreign_ips:
            counter = Counter(foreign_ips)
            frequent_ips = [f"{ip}: {count} 次连接" for ip, count in counter.most_common(10)]
            result.findings.append(Finding(
                id=f"{MODULE}-foreign-ips",
                module=MODULE,
                title="外部 IP 连接统计",
                severity=Severity.info,
                summary=f"检测到 {len(counter)} 个外部 IP 连接",
                evidence=frequent_ips,
                recommendation="对高频连接 IP 进行威胁情报查询",
                tags=["network", "external", "ip"],
                confidence=0.6,
            ))

        iptables_result = run_command(["iptables", "-L", "-n"], timeout=10)
        if iptables_result.ok and len(iptables_result.stdout.strip()) < 100:
            result.findings.append(Finding(
                id=f"{MODULE}-no-firewall",
                module=MODULE,
                title="防火墙规则为空",
                severity=Severity.medium,
                summary="iptables 规则为空，系统可能缺乏网络防护",
                evidence=["当前 iptables 规则几乎为空"],
                recommendation="配置必要的防火墙规则，限制不必要的端口访问",
                tags=["network", "firewall", "iptables"],
                confidence=0.9,
            ))

        result.data["total_connections"] = len(connections)
        result.data["suspicious_count"] = len(suspicious_connections)
        result.summary = f"分析 {len(connections)} 个网络连接，可疑连接 {len(suspicious_connections)} 个"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"网络分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
