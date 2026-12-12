
import subprocess
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

from auditor.lighthouse import LighthouseAnalyzer, LighthouseError


@pytest.fixture
def lighthouse(tmp_path):
    node_modules = tmp_path / "node_modules" / "lighthouse" / "cli"
    node_modules.mkdir(parents=True)

    cli = node_modules / "index.js"
    cli.write_text("// test lighthouse cli", encoding="utf-8")

    return LighthouseAnalyzer(
        project_dir=tmp_path,
        timeout=5,
        node_path="node",
    )


def test_parse_report_scores_and_metrics():
    report = {
        "categories": {
            "performance": {"score": 0.91},
            "accessibility": {"score": None},
            "best-practices": {"score": 1},
            "seo": {"score": 0.73},
        },
        "audits": {
            "first-contentful-paint": {
                "numericValue": 1200,
                "displayValue": "1.2 s",
            },
            "cumulative-layout-shift": {
                "numericValue": 0.05,
                "displayValue": "0.05",
            },
            "button-name": {
                "score": 0.5,
                "title": "Button names",
            },
        },
    }

    lighthouse = LighthouseAnalyzer(
        timeout=5,
        node_path="node",
    )

    result = lighthouse.parse_report(
        report,
        "https://example.com",
    )

    assert result.performance == 91
    assert result.accessibility is None
    assert result.best_practices == 100
    assert result.seo == 73

    assert result.metrics["first-contentful-paint"] == 1200
    assert result.audits["button-name"]["score"] == 50


def test_missing_categories_are_null():
    lighthouse = LighthouseAnalyzer(
        timeout=5,
        node_path="node",
    )

    result = lighthouse.parse_report(
        {
            "categories": {},
            "audits": {},
        },
        "https://example.com",
    )

    assert result.performance is None
    assert result.accessibility is None
    assert result.metrics == {}


def test_lighthouse_command_failure(lighthouse):
    def fail(*args, **kwargs):
        return CompletedProcess(
            args=args[0],
            returncode=1,
            stdout="",
            stderr="Chrome failed",
        )

    with patch(
        "auditor.lighthouse.subprocess.run",
        side_effect=fail,
    ):
        with pytest.raises(
            LighthouseError,
            match="exited with code 1",
        ):
            lighthouse.analyze("https://example.com")


def test_invalid_lighthouse_json(lighthouse):
    def write_invalid(*args, **kwargs):
        command = args[0]

        output_arg = next(
            arg
            for arg in command
            if arg.startswith("--output-path=")
        )

        report_path = Path(
            output_arg.split("=", 1)[1]
        )

        report_path.write_text(
            "{invalid",
            encoding="utf-8",
        )

        return CompletedProcess(
            args=command,
            returncode=0,
            stdout="",
            stderr="",
        )

    with patch(
        "auditor.lighthouse.subprocess.run",
        side_effect=write_invalid,
    ):
        with pytest.raises(
            LighthouseError,
            match="invalid JSON",
        ):
            lighthouse.analyze("https://example.com")


def test_convert_score():
    lighthouse = LighthouseAnalyzer()

    assert lighthouse.convert_score(0) == 0
    assert lighthouse.convert_score(0.5) == 50
    assert lighthouse.convert_score(0.91) == 91
    assert lighthouse.convert_score(1) == 100
    assert lighthouse.convert_score(100) == 100
    assert lighthouse.convert_score(None) is None
    assert lighthouse.convert_score("invalid") is None


def test_lighthouse_timeout(lighthouse):
    with patch(
        "auditor.lighthouse.subprocess.run",
        side_effect=subprocess.TimeoutExpired(
            cmd="lighthouse",
            timeout=5,
        ),
    ):
        with pytest.raises(
            LighthouseError,
            match="timed out",
        ):
            lighthouse.analyze("https://example.com")
