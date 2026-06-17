from __future__ import annotations

import os
import time
from pathlib import Path

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux
from backend.app.utils.subprocesses import run_command

MODULE = "processes"
DISPLAY = "进程分析与隐藏PID检测"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持进程分析"
        return result

    try:
        ps_pids = set()
        proc_pids = set()

        ps_result = run_command(["ps", "-eo", "pid"], timeout=10)
        if ps_result.ok:
            for line in ps_result.stdout.splitlines():
                line = line.strip()
                if line.isdigit() and line != "0":
                    ps_pids.add(int(line))

        for item in os.listdir("/proc"):
            if item.isdigit() and item != "0":
                proc_pids.add(int(item))

        hidden_pids = proc_pids - ps_pids

        if hidden_pids:
            result.findings.append(Finding(
                id=f"{MODULE}-hidden-pids",
                module=MODULE,
                title="发现隐藏进程 PID",
                severity=Severity.critical,
                summary=f"检测到 {len(hidden_pids)} 个在 /proc 中存在但 ps 命令看不到的隐藏进程，可能为 Rootkit 后门",
                evidence=[f"隐藏 PID: {pid}" for pid in sorted(hidden_pids)[:20]],
                recommendation="使用 lsof / netstat 对隐藏 PID 进行深度分析，使用 chkrootkit/rkhunter 扫描 Rootkit",
                tags=["process", "rootkit", "hidden"],
                confidence=0.95,
            ))

        suspicious_processes = []
        for pid in sorted(list(ps_pids | proc_pids))[:500]:
            try:
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    cmdline = f.read().replace(b"\x00", b" ").decode("utf-8", errors="replace").strip()

                cmdline_lower = cmdline.lower()

                suspicious_keywords = [
                    ("nc -e", "netcat 反弹 shell"),
                    ("ncat -e", "ncat 反弹 shell"),
                    ("bash -i >& /dev/tcp/", "bash 反向 shell"),
                    ("socat tcp:", "socat 反弹连接"),
                    ("python.*socket", "Python socket 后门"),
                    ("perl.*socket", "Perl socket 后门"),
                    ("rm -rf /", "危险删除命令"),
                    ("wget.*http", "可疑远程下载"),
                    ("curl.*http", "可疑远程下载"),
                    ("dd if=", "可疑磁盘操作"),
                    ("chmod 777", "全权限文件设置"),
                    (".bin /bin/sh", "内存马执行"),
                    ("[kthreadd] fake", "伪装内核线程"),
                ]

                for keyword, desc in suspicious_keywords:
                    if keyword.replace(".*", " ") in cmdline_lower or keyword in cmdline_lower:
                        suspicious_processes.append(f"PID {pid}: {desc} - {cmdline[:100]}")
                        break

                if not cmdline and pid > 100:
                    try:
                        with open(f"/proc/{pid}/comm", "r") as f:
                            comm = f.read().strip()
                        if comm not in ["kthreadd", "migration", "ksoftirqd", "kworker", "rcu", "idle_inject"]:
                            suspicious_processes.append(f"PID {pid}: 空命令行，进程名: {comm}")
                    except:
                        pass

            except (IOError, OSError):
                continue

        if suspicious_processes:
            result.findings.append(Finding(
                id=f"{MODULE}-suspicious-cmdline",
                module=MODULE,
                title="发现可疑命令行进程",
                severity=Severity.high,
                summary=f"检测到 {len(suspicious_processes)} 个可疑命令行，可能为恶意程序或后门",
                evidence=suspicious_processes[:30],
                recommendation="使用 kill 终止可疑进程，使用 strings /proc/[pid]/exe 分析二进制文件",
                tags=["process", "suspicious", "backdoor"],
                confidence=0.85,
            ))

        high_cpu_pids = []
        top_result = run_command(["ps", "-eo", "pid,%cpu,comm", "--sort=-%cpu"], timeout=10)
        if top_result.ok:
            for line in top_result.stdout.splitlines()[1:11]:
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        cpu = float(parts[1])
                        if cpu > 80:
                            high_cpu_pids.append(f"PID {parts[0]} CPU {cpu}% - {parts[2]}")
                    except:
                        pass

        if high_cpu_pids:
            result.findings.append(Finding(
                id=f"{MODULE}-high-cpu",
                module=MODULE,
                title="高 CPU 占用进程",
                severity=Severity.medium,
                summary=f"检测到 {len(high_cpu_pids)} 个 CPU 占用超过 80% 的进程，可能为挖矿程序",
                evidence=high_cpu_pids,
                recommendation="排查进程路径和网络连接，确认是否为恶意挖矿程序",
                tags=["process", "mining", "cpu"],
                confidence=0.7,
            ))

        result.data["total_processes"] = len(ps_pids)
        result.data["hidden_pids"] = sorted(list(hidden_pids))
        result.summary = f"分析 {len(ps_pids)} 个进程，隐藏 PID {len(hidden_pids)} 个，可疑命令行 {len(suspicious_processes)} 个"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"进程分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
