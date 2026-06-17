from __future__ import annotations

import time
from pathlib import Path

from backend.app.models import Finding, ModuleResult, Severity
from backend.app.utils.platform import is_linux
from backend.app.utils.subprocesses import run_command

MODULE = "memory"
DISPLAY = "内存使用与异常进程检测"


def run() -> ModuleResult:
    start = time.perf_counter()
    result = ModuleResult(module=MODULE, display_name=DISPLAY, status="done")

    if not is_linux():
        result.status = "unsupported"
        result.summary = "非 Linux 环境不支持内存分析"
        return result

    try:
        meminfo_path = Path("/proc/meminfo")
        if meminfo_path.exists():
            content = meminfo_path.read_text()
            mem_data = {}
            for line in content.splitlines():
                parts = line.split(":")
                if len(parts) >= 2:
                    mem_data[parts[0].strip()] = parts[1].strip()
            result.data["memory"] = mem_data

            mem_total = int(mem_data.get("MemTotal", "0").split()[0])
            mem_free = int(mem_data.get("MemFree", "0").split()[0])
            mem_available = int(mem_data.get("MemAvailable", "0").split()[0])

            usage_percent = ((mem_total - mem_available) / mem_total * 100) if mem_total > 0 else 0
            if usage_percent > 90:
                result.findings.append(Finding(
                    id=f"{MODULE}-high-usage",
                    module=MODULE,
                    title="内存使用率过高",
                    severity=Severity.medium,
                    summary=f"当前内存使用率达到 {usage_percent:.1f}%，可能存在内存泄漏或挖矿程序",
                    evidence=[f"总内存: {mem_total} kB", f"可用内存: {mem_available} kB", f"使用率: {usage_percent:.1f}%"],
                    recommendation="使用 top/htop 定位高内存占用进程，检查是否为恶意程序",
                    tags=["memory", "usage", "leak"],
                    confidence=0.8,
                ))

        ps_result = run_command(["ps", "-eo", "pid,user,%mem,%cpu,comm", "--sort=-%mem"], timeout=10)
        high_memory_processes = []
        if ps_result.ok:
            for line in ps_result.stdout.splitlines()[1:21]:
                parts = line.split()
                if len(parts) >= 5:
                    try:
                        mem_percent = float(parts[2])
                        if mem_percent > 30:
                            high_memory_processes.append(f"PID {parts[0]} {parts[4]} 内存: {parts[2]}% CPU: {parts[3]}%")
                    except:
                        pass
            result.data["top_memory_processes"] = ps_result.stdout.splitlines()[:20]

        if high_memory_processes:
            result.findings.append(Finding(
                id=f"{MODULE}-high-mem-process",
                module=MODULE,
                title="发现高内存占用进程",
                severity=Severity.info,
                summary=f"检测到 {len(high_memory_processes)} 个内存占用超过 30% 的进程",
                evidence=high_memory_processes,
                recommendation="检查高内存进程是否为业务正常程序",
                tags=["memory", "process", "high-usage"],
                confidence=0.6,
            ))

        loadavg_path = Path("/proc/loadavg")
        if loadavg_path.exists():
            loadavg = loadavg_path.read_text().strip()
            result.data["loadavg"] = loadavg
            load1 = float(loadavg.split()[0])
            if load1 > 8:
                result.findings.append(Finding(
                    id=f"{MODULE}-high-load",
                    module=MODULE,
                    title="系统负载过高",
                    severity=Severity.medium,
                    summary=f"1分钟平均负载达到 {load1}，系统可能过载或存在挖矿程序",
                    evidence=[f"负载: {loadavg}"],
                    recommendation="排查 CPU 密集型进程，确认是否为恶意程序",
                    tags=["memory", "loadavg", "mining"],
                    confidence=0.7,
                ))

        oom_result = run_command(["dmesg", "-T", "-l", "err"], timeout=10)
        if oom_result.ok and "Out of memory" in oom_result.stdout:
            result.findings.append(Finding(
                id=f"{MODULE}-oom",
                module=MODULE,
                title="检测到 OOM 内存不足事件",
                severity=Severity.high,
                summary="系统触发 OOM killer，内存严重不足",
                evidence=["dmesg 中存在 OOM 记录"],
                recommendation="检查被 OOM kill 的进程，排查内存泄漏原因",
                tags=["memory", "oom", "crash"],
                confidence=0.9,
            ))

        result.summary = f"内存分析完成，发现 {len(result.findings)} 项潜在问题"

    except Exception as e:
        result.status = "error"
        result.errors.append(f"内存分析失败: {str(e)}")

    result.duration_ms = int((time.perf_counter() - start) * 1000)
    return result
