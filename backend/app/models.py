from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class Severity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class EvidenceMetadata(BaseModel):
    collector: str = ""
    collected_at: datetime = Field(default_factory=lambda: datetime.now().astimezone())
    command: List[str] = Field(default_factory=list)
    exit_code: Optional[int] = None
    truncated: bool = False
    sha256: str = ""


class Finding(BaseModel):
    id: str
    module: str
    title: str
    severity: Severity
    summary: str
    evidence: List[str] = Field(default_factory=list)
    evidence_metadata: List[EvidenceMetadata] = Field(default_factory=list)
    recommendation: str = ""
    tags: List[str] = Field(default_factory=list)
    confidence: float = 0.8
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ModuleResult(BaseModel):
    module: str
    display_name: str
    status: Literal["pending", "running", "done", "error", "unsupported"] = "pending"
    findings: List[Finding] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    duration_ms: Optional[int] = None
    summary: str = ""
    data: Dict[str, Any] = Field(default_factory=dict)


class ScanStatus(BaseModel):
    scan_id: str
    status: Literal["idle", "running", "done", "cancelled"]
    progress: int = 0
    current_module: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    modules: List[ModuleResult] = Field(default_factory=list)
    findings: List[Finding] = Field(default_factory=list)


class ScanStartRequest(BaseModel):
    modules: Optional[List[str]] = None


class ThreatIntelConfig(BaseModel):
    enabled: bool = False
    mode: Literal["off", "test", "virustotal"] = "off"
    api_key_configured: bool = False
    external_allowed: bool = False


class ThreatIntelUpdate(BaseModel):
    mode: Literal["off", "test", "virustotal"] = "off"
    confirm_external: bool = False


class KillProcessRequest(BaseModel):
    pid: int
    confirm: bool = False
    reason: str = ""


class KillProcessResponse(BaseModel):
    success: bool
    pid: int
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    ok: bool = True
    app: str
    version: str
    platform: str
    is_linux: bool
    is_root: bool
    hostname: str
    ips: List[str]
    os_version: str
    threat_intel: ThreatIntelConfig


class GuideCategory(BaseModel):
    id: str
    title: str
    description: str
    icon: str = "🔍"
    modules: List[str] = Field(default_factory=list)
    steps: List[str] = Field(default_factory=list)
