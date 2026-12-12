
"""Lighthouse CLI integration and report parsing."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from auditor.models import LighthouseResult


class LighthouseError(RuntimeError):
    """Raised when Lighthouse cannot produce a usable report."""


class LighthouseAnalyzer:
    """Runs Lighthouse and converts its JSON report into application models."""

    METRIC_AUDIT_IDS = (
        "first-contentful-paint",
        "largest-contentful-paint",
        "speed-index",
        "total-blocking-time",
        "cumulative-layout-shift",
        "interaction-to-next-paint",
    )

    METRIC_LABELS = {
        "first-contentful-paint": "First Contentful Paint",
        "largest-contentful-paint": "Largest Contentful Paint",
        "speed-index": "Speed Index",
        "total-blocking-time": "Total Blocking Time",
        "cumulative-layout-shift": "Cumulative Layout Shift",
        "interaction-to-next-paint": "Interaction to Next Paint",
    }

    def __init__(
        self,
        project_dir: str | Path | None = None,
        timeout: int = 180,
        chrome_path: str | Path | None = None,
        node_path: str | None = None,
    ) -> None:
        self.project_dir = Path(
            project_dir or Path(__file__).resolve().parent.parent
        )
        self.timeout = timeout
        self.chrome_path = chrome_path or self._find_chrome()
        self.node_path = node_path or shutil.which("node")

    @staticmethod
    def _find_chrome() -> str | None:
        candidates = (
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
            Path.home()
            / "AppData"
            / "Local"
            / "Google"
            / "Chrome"
            / "Application"
            / "chrome.exe",
        )

        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)

        return (
            shutil.which("google-chrome")
            or shutil.which("chrome")
            or shutil.which("chromium")
        )

    def _find_lighthouse_cli(self) -> Path:
        candidates = (
            self.project_dir / "node_modules" / "lighthouse" / "cli" / "index.js",
            self.project_dir.parent
            / "node_modules"
            / "lighthouse"
            / "cli"
            / "index.js",
        )

        for candidate in candidates:
            if candidate.is_file():
                return candidate

        raise LighthouseError(
            "Lighthouse CLI was not found. Run 'npm install lighthouse@13.8.0'."
        )

    @staticmethod
    def convert_score(score: Any) -> float | None:
        """Convert a Lighthouse 0-1 score to a 0-100 rounded score."""
        if score is None:
            return None

        try:
            numeric = float(score)
        except (TypeError, ValueError):
            return None

        numeric = max(0.0, min(1.0, numeric))

        return round(numeric * 100, 1)

    def parse_report(
        self,
        report: dict[str, Any],
        url: str,
    ) -> LighthouseResult:
        """Parse Lighthouse category, metric, and audit data."""
        categories = report.get("categories") or {}
        result = LighthouseResult(url=url)

        result.performance = self.convert_score(
            (categories.get("performance") or {}).get("score")
        )
        result.accessibility = self.convert_score(
            (categories.get("accessibility") or {}).get("score")
        )
        result.best_practices = self.convert_score(
            (categories.get("best-practices") or {}).get("score")
        )
        result.seo = self.convert_score(
            (categories.get("seo") or {}).get("score")
        )

        audits = report.get("audits") or {}

        for audit_id in self.METRIC_AUDIT_IDS:
            audit = audits.get(audit_id)

            if not isinstance(audit, dict):
                continue

            numeric_value = audit.get("numericValue")
            display_value = audit.get("displayValue")

            value = (
                numeric_value
                if numeric_value is not None
                else display_value
            )

            result.metrics[audit_id] = value
            result.metrics[self.METRIC_LABELS[audit_id]] = value

        for audit_id, audit in audits.items():
            if not isinstance(audit, dict):
                continue

            if audit_id in self.METRIC_AUDIT_IDS:
                continue

            score = audit.get("score")

            if score is not None:
                score = self.convert_score(score)

            result.audits[audit_id] = {
                "title": audit.get("title"),
                "description": audit.get("description"),
                "score": score,
                "scoreDisplayMode": audit.get("scoreDisplayMode"),
                "displayValue": audit.get("displayValue"),
                "numericValue": audit.get("numericValue"),
                "numericUnit": audit.get("numericUnit"),
            }

        return result

    def analyze(self, url: str) -> LighthouseResult:
        """Run Lighthouse and return parsed results for a URL."""
        if not self.node_path:
            raise LighthouseError(
                "Node.js executable 'node' was not found in PATH."
            )

        lighthouse_cli = self._find_lighthouse_cli()

        with tempfile.TemporaryDirectory(
            prefix="post-deploy-lighthouse-"
        ) as temp_dir:
            report_path = Path(temp_dir) / "lighthouse-report.json"

            command = [
                self.node_path,
                str(lighthouse_cli),
                url,
                "--output=json",
                f"--output-path={report_path}",
                "--quiet",
                "--only-categories=performance,accessibility,best-practices,seo",
                "--chrome-flags=--headless --disable-gpu --no-sandbox",
            ]

            if self.chrome_path:
                command.append(f"--chrome-path={self.chrome_path}")

            try:
                completed = subprocess.run(
                    command,
                    cwd=str(self.project_dir),
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    check=False,
                )

            except subprocess.TimeoutExpired as error:
                raise LighthouseError(
                    f"Lighthouse timed out after {self.timeout} seconds."
                ) from error

            except OSError as error:
                raise LighthouseError(
                    f"Could not start Lighthouse: {error}"
                ) from error

            if not report_path.is_file():
                stderr = (completed.stderr or "").strip()
                stdout = (completed.stdout or "").strip()

                detail = stderr or stdout

                if len(detail) > 500:
                    detail = detail[:500].rstrip() + "..."

                if completed.returncode != 0:
                    message = (
                        f"Lighthouse exited with code {completed.returncode}"
                    )
                else:
                    message = (
                        "Lighthouse did not create a JSON report"
                    )

                if detail:
                    message += f": {detail}"

                raise LighthouseError(message)

            try:
                with report_path.open(
                    "r",
                    encoding="utf-8",
                ) as report_file:
                    report = json.load(report_file)

            except json.JSONDecodeError as error:
                raise LighthouseError(
                    f"Lighthouse produced invalid JSON: {error}"
                ) from error

            except OSError as error:
                raise LighthouseError(
                    f"Could not read Lighthouse JSON: {error}"
                ) from error

            if not isinstance(report, dict):
                raise LighthouseError(
                    "Lighthouse JSON root is not an object."
                )

            result = self.parse_report(report, url)

            if completed.returncode != 0:
                result.audits["_lighthouse_command"] = {
                    "title": "Lighthouse command warning",
                    "description": (
                        f"Lighthouse exited with code {completed.returncode}"
                    ),
                    "score": None,
                    "scoreDisplayMode": "informative",
                    "displayValue": None,
                    "numericValue": None,
                    "numericUnit": None,
                }

            return result


# Compatibility name for callers using the older API.
LighthouseAuditor = LighthouseAnalyzer
