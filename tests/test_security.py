from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models import Finding, ScanStatus, Severity
from backend.app.report import render_report


def test_mutation_requires_local_session():
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        denied = client.post("/api/scan/cancel")
        assert denied.status_code == 403
        assert client.get("/api/case/export").status_code == 403
        assert client.get("/api/session").status_code == 200
        assert client.post("/api/scan/cancel").status_code == 200
        case_response = client.get("/api/case/export")
        assert case_response.status_code == 200
        assert case_response.headers["content-type"] == "application/zip"


def test_remote_host_is_rejected():
    with TestClient(app, base_url="http://192.0.2.10:8000") as client:
        assert client.get("/api/health").status_code == 403


def test_cross_site_origin_is_rejected():
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert client.get("/api/session", headers={"Origin": "https://example.com"}).status_code == 403


def test_report_escapes_untrusted_evidence():
    status = ScanStatus(
        scan_id="test",
        status="done",
        findings=[Finding(id="f1", module="logs", title="unsafe", severity=Severity.high,
                          summary="sample", evidence=["<script>alert(1)</script>"], recommendation="review")],
    )
    html = render_report(status)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
