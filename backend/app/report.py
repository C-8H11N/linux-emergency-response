from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from jinja2 import Environment, FileSystemLoader

from backend.app.config import APP_NAME, APP_VERSION, TEMPLATES_DIR
from backend.app.models import ScanStatus
from backend.app.utils.platform import get_hostname, get_os_version, is_root


def render_report(scan_status: ScanStatus) -> str:
    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR), autoescape=True)
    template = env.get_template("report.html.j2")
    counts = Counter(f.severity.value for f in scan_status.findings)
    return template.render(
        app_name=APP_NAME,
        version=APP_VERSION,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        hostname=get_hostname(),
        os_version=get_os_version(),
        is_root=is_root(),
        status=scan_status,
        severity_counts=dict(counts),
    )
