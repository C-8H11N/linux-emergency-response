from __future__ import annotations

import os
import platform
import socket
from pathlib import Path

from backend.app.utils.subprocesses import run_command


def is_linux() -> bool:
    return platform.system() == "Linux"


def is_root() -> bool:
    if not is_linux():
        return False
    return os.geteuid() == 0


def get_hostname() -> str:
    return socket.gethostname()


def get_ips() -> list[str]:
    ips = []
    try:
        hostname = get_hostname()
        addrinfo = socket.getaddrinfo(hostname, None)
        for addr in addrinfo:
            ip = addr[4][0]
            if ip and not ip.startswith("127.") and not ip.startswith("::"):
                ips.append(ip)
    except:
        pass
    if not ips:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ips.append(s.getsockname()[0])
            s.close()
        except:
            pass
    return list(set(ips))


def get_os_version() -> str:
    if not is_linux():
        return platform.platform()
    try:
        for path in ["/etc/os-release", "/etc/redhat-release", "/etc/issue"]:
            if Path(path).exists():
                with open(path, "r") as f:
                    content = f.read().strip()
                    if "PRETTY_NAME" in content:
                        for line in content.splitlines():
                            if line.startswith("PRETTY_NAME"):
                                return line.split("=", 1)[1].strip('"')
                    return content.splitlines()[0][:80]
    except:
        pass
    return f"{platform.system()} {platform.release()}"


def get_runlevel() -> str:
    if not is_linux():
        return "N/A"
    try:
        result = run_command(["who", "-r"])
        if result.ok:
            return result.stdout.strip()
    except:
        pass
    return "unknown"
