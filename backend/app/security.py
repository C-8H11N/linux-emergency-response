from __future__ import annotations

import os
import signal

from backend.app.models import KillProcessRequest, KillProcessResponse
from backend.app.utils.platform import is_linux, is_root

CRITICAL_PROCESSES = {
    "systemd", "init", "sshd", "bash", "cron", "crond",
    "rsyslog", "syslog", "journald", "network", "NetworkManager",
    "dbus-daemon", "polkitd", "udevd", "systemd-journald",
    "systemd-logind", "systemd-udevd", "agetty", "login",
}


def kill_process(req: KillProcessRequest) -> KillProcessResponse:
    if not req.confirm:
        return KillProcessResponse(
            success=False,
            pid=req.pid,
            message="需要显式确认才能终止进程",
        )

    if not is_linux():
        return KillProcessResponse(
            success=False,
            pid=req.pid,
            message="仅支持 Linux 环境",
        )

    if req.pid <= 1:
        return KillProcessResponse(
            success=False,
            pid=req.pid,
            message="PID 1 (init/systemd) 为关键系统进程，禁止终止",
        )

    try:
        process_name = get_process_name(req.pid)
        if process_name.lower() in CRITICAL_PROCESSES:
            return KillProcessResponse(
                success=False,
                pid=req.pid,
                message=f"进程 '{process_name}' 为关键系统进程，禁止终止",
            )

        os.kill(req.pid, signal.SIGTERM)

        return KillProcessResponse(
            success=True,
            pid=req.pid,
            message=f"已发送 SIGTERM 到进程 {req.pid}",
            details={"process_name": process_name, "reason": req.reason},
        )
    except ProcessLookupError:
        return KillProcessResponse(
            success=False,
            pid=req.pid,
            message=f"进程 {req.pid} 不存在",
        )
    except PermissionError:
        return KillProcessResponse(
            success=False,
            pid=req.pid,
            message="权限不足，需要 root 权限终止此进程",
        )
    except Exception as e:
        return KillProcessResponse(
            success=False,
            pid=req.pid,
            message=f"终止进程失败: {str(e)}",
        )


def get_process_name(pid: int) -> str:
    try:
        with open(f"/proc/{pid}/comm", "r") as f:
            return f.read().strip()
    except:
        return "unknown"
