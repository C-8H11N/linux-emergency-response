from backend.app.models import EvidenceMetadata, Finding, Severity


def test_evidence_metadata_defaults_are_serializable():
    finding = Finding(id="sample", module="processes", title="sample", severity=Severity.info, summary="sample")
    finding.evidence_metadata.append(EvidenceMetadata(collector="unit-test", sha256="a" * 64))
    payload = finding.model_dump(mode="json")
    assert payload["evidence_metadata"][0]["collector"] == "unit-test"
    assert payload["evidence_metadata"][0]["sha256"] == "a" * 64
