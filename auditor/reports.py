"""JSON and HTML report generation."""

from __future__ import annotations

import html
import json
import re
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from auditor.models import AuditResult


def _safe_report_name(target_url: str, timestamp: str) -> str:
    host = urlparse(target_url).netloc or "audit"
    safe_host = re.sub(r"[^A-Za-z0-9.-]+", "-", host).strip("-") or "audit"
    safe_timestamp = re.sub(r"[^0-9]+", "", timestamp)
    return f"{safe_host}-{safe_timestamp}"


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _to_json_object(result: AuditResult, timestamp: str) -> dict[str, object]:
    data = asdict(result)
    data["timestamp"] = timestamp
    data["target_url"] = result.target_url
    return data


def generate_json_report(
    result: AuditResult,
    output_dir: str | Path,
    *,
    timestamp: str | None = None,
    output_path: str | Path | None = None,
) -> Path:
    """Write an audit result as JSON and return the created path."""
    timestamp = timestamp or _timestamp()
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = Path(output_path) if output_path is not None else (
        directory / f"{_safe_report_name(result.target_url, timestamp)}.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_to_json_object(result, timestamp), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def generate_html_report(
    result: AuditResult,
    output_dir: str | Path,
    *,
    timestamp: str | None = None,
    output_path: str | Path | None = None,
) -> Path:
    """Write a human-readable HTML audit report and return the created path."""
    timestamp = timestamp or _timestamp()
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = Path(output_path) if output_path is not None else (
        directory / f"{_safe_report_name(result.target_url, timestamp)}.html"
    )
    path.parent.mkdir(parents=True, exist_ok=True)

    page_rows = []
    for page in result.pages:
        page_rows.append(
            "<tr>"
            f"<td>{html.escape(page.url)}</td>"
            f"<td>{page.status_code if page.status_code is not None else '-'}</td>"
            f"<td>{html.escape(page.final_url or '-')}</td>"
            f"<td>{html.escape(page.title or '-')}</td>"
            f"<td>{html.escape(page.error or '-')}</td>"
            "</tr>"
        )

    network_rows = []
    for request in result.network_requests:
        network_rows.append(
            "<tr>"
            f"<td>{html.escape(request.url)}</td>"
            f"<td>{html.escape(request.method)}</td>"
            f"<td>{html.escape(request.resource_type)}</td>"
            f"<td>{request.status if request.status is not None else '-'}</td>"
            f"<td>{'Failed' if request.failed else 'OK'}</td>"
            f"<td>{html.escape(request.error or '-')}</td>"
            "</tr>"
        )

    lighthouse_sections = []
    for lighthouse in result.lighthouse_results:
        categories = (
            ("Performance", lighthouse.performance),
            ("Accessibility", lighthouse.accessibility),
            ("Best Practices", lighthouse.best_practices),
            ("SEO", lighthouse.seo),
        )
        category_rows = "".join(
            f"<tr><td>{name}</td><td>{'-' if score is None else f'{score:.1f}'}</td></tr>"
            for name, score in categories
        )
        metric_rows = "".join(
            f"<tr><td>{html.escape(str(name))}</td><td>{html.escape(str(value))}</td></tr>"
            for name, value in lighthouse.metrics.items()
        )
        lighthouse_sections.append(
            "<section>"
            f"<h2>Lighthouse: {html.escape(lighthouse.url)}</h2>"
            "<h3>Category scores</h3>"
            f"<table><thead><tr><th>Category</th><th>Score</th></tr></thead><tbody>{category_rows}</tbody></table>"
            "<h3>Performance metrics</h3>"
            f"<table><thead><tr><th>Metric</th><th>Value</th></tr></thead><tbody>{metric_rows}</tbody></table>"
            "</section>"
        )

    errors = "".join(
        f"<li>{html.escape(error)}</li>" for error in result.errors
    )
    warnings = "".join(
        f"<li>{html.escape(warning)}</li>" for warning in result.warnings
    )

    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Post-Deployment Audit - {html.escape(result.target_url)}</title>
<style>body{{font-family:Arial,sans-serif;margin:2rem;color:#1f2937}}table{{border-collapse:collapse;width:100%;margin-bottom:1.5rem}}th,td{{border:1px solid #d1d5db;padding:.5rem;text-align:left;vertical-align:top}}th{{background:#f3f4f6}}section{{margin-top:2rem}}.error{{color:#b91c1c}}.warning{{color:#92400e}}</style>
</head><body>
<h1>Post-Deployment Audit</h1>
<p><strong>Target:</strong> {html.escape(result.target_url)}</p>
<p><strong>Timestamp:</strong> {html.escape(timestamp)}</p>
<section><h2>Pages ({len(result.pages)})</h2><table><thead><tr><th>URL</th><th>Status</th><th>Final URL</th><th>Title</th><th>Error</th></tr></thead><tbody>{''.join(page_rows)}</tbody></table></section>
<section><h2>Network requests ({len(result.network_requests)})</h2><table><thead><tr><th>URL</th><th>Method</th><th>Type</th><th>Status</th><th>Result</th><th>Error</th></tr></thead><tbody>{''.join(network_rows)}</tbody></table></section>
{''.join(lighthouse_sections)}
<section><h2>Errors</h2><ul class="error">{errors or '<li>None</li>'}</ul></section>
<section><h2>Warnings</h2><ul class="warning">{warnings or '<li>None</li>'}</ul></section>
</body></html>"""
    path.write_text(document, encoding="utf-8")
    return path


def generate_reports(
    result: AuditResult,
    output_dir: str | Path,
    *,
    timestamp: str | None = None,
) -> tuple[Path, Path]:
    """Generate both JSON and HTML reports into a directory."""
    timestamp = timestamp or _timestamp()
    json_path = generate_json_report(result, output_dir, timestamp=timestamp)
    html_path = generate_html_report(result, output_dir, timestamp=timestamp)
    return json_path, html_path
