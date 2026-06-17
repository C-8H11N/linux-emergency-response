from __future__ import annotations

import os
import socket
from pathlib import Path

from backend.app import __version__
from backend.app.models import ThreatIntelConfig

APP_NAME = "Linux 应急响应助手"
APP_VERSION = __version__
HOST = "127.0.0.1"


def _find_free_port(start: int = 8000, max_tries: int = 10) -> int:
    for port in range(start, start + max_tries):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((HOST, port))
                return port
        except OSError:
            continue
    return start


PORT = int(os.getenv("LINUX_ER_PORT", _find_free_port(8000)))
BASE_PATH = Path(__file__).resolve().parent
STATIC_DIR = BASE_PATH / "static"
TEMPLATES_DIR = BASE_PATH / "templates"


def threat_intel_config() -> ThreatIntelConfig:
    external_allowed = os.getenv("LINUX_ER_ENABLE_EXTERNAL_INTEL", "").lower() in {"1", "true", "yes", "on"}
    api_key_configured = bool(os.getenv("LINUX_ER_VT_API_KEY"))
    return ThreatIntelConfig(
        enabled=False,
        mode="off",
        api_key_configured=api_key_configured,
        external_allowed=external_allowed,
    )


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]
