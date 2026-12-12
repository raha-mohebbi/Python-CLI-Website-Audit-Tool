import json

from auditor.models import AuditResult, LighthouseResult, NetworkRequest, PageResult
from auditor.reports import generate_json_report, generate_html_report


def test_report_generation(tmp_path):
    result = AuditResult(
        target_url="https://example.com",
        pages=[PageResult(url="https://example.com", status_code=200)],
        network_requests=[
            NetworkRequest(
                url="https://example.com/app.js",
                method="GET",
                resource_type="script",
                status=200,
            )
        ],
        lighthouse_results=[
            LighthouseResult(url="https://example.com", performance=95)
        ],
        errors=[],
        warnings=["Test warning"],
    )

    json_path = generate_json_report(result, tmp_path, timestamp="2026-01-01T00:00:00+00:00")
    html_path = generate_html_report(result, tmp_path, timestamp="2026-01-01T00:00:00+00:00")

    assert json_path.is_file()
    assert html_path.is_file()
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["target_url"] == "https://example.com"
    assert data["pages"][0]["status_code"] == 200
    assert "Post-Deployment Audit" in html_path.read_text(encoding="utf-8")
