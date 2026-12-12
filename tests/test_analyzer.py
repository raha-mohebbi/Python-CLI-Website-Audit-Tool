
import pytest

from auditor.analyzer import WebsiteAuditor
from auditor.models import (
    LighthouseResult,
    NetworkRequest,
    PageResult,
)


def test_page_result_defaults():
    page = PageResult(url="https://example.com")

    assert page.url == "https://example.com"
    assert page.status_code is None
    assert page.title is None
    assert page.links == []


def test_analyzer_collects_component_errors():
    class FailingCrawler:
        def crawl(self):
            raise RuntimeError("crawl unavailable")

    class FailingNetwork:
        last_error = None

        def monitor(self, url):
            raise RuntimeError("chrome unavailable")

    class FailingLighthouse:
        def analyze(self, url):
            raise RuntimeError("lighthouse unavailable")

    auditor = WebsiteAuditor(
        crawler=FailingCrawler(),
        network_monitor=FailingNetwork(),
        lighthouse_analyzer=FailingLighthouse(),
    )

    result = auditor.audit("https://example.com")

    assert "Crawl failed: crawl unavailable" in result.errors
    assert "Network monitoring failed: chrome unavailable" in result.errors
    assert "Lighthouse failed: lighthouse unavailable" in result.errors


def test_analyzer_skip_flags_prevent_components():
    auditor = WebsiteAuditor()

    result = auditor.audit(
        "https://example.com",
        skip_crawl=True,
        skip_network=True,
        skip_lighthouse=True,
    )

    assert result.pages == []
    assert result.network_requests == []
    assert result.lighthouse_results == []
    assert result.errors == []


def test_invalid_lighthouse_timeout():
    with pytest.raises(
        ValueError,
        match="lighthouse_timeout",
    ):
        WebsiteAuditor(lighthouse_timeout=0)


def test_analyzer_collects_successful_results():
    class SuccessfulCrawler:
        def crawl(self):
            return [
                PageResult(
                    url="https://example.com",
                    status_code=200,
                    title="Example",
                )
            ]

    class SuccessfulNetwork:
        last_error = None

        def monitor(self, url):
            return [
                NetworkRequest(
                    url=url,
                    method="GET",
                    resource_type="document",
                    status=200,
                )
            ]

    class SuccessfulLighthouse:
        def analyze(self, url):
            return LighthouseResult(
                url=url,
                performance=95,
            )

    auditor = WebsiteAuditor(
        crawler=SuccessfulCrawler(),
        network_monitor=SuccessfulNetwork(),
        lighthouse_analyzer=SuccessfulLighthouse(),
    )

    result = auditor.audit("https://example.com")

    assert len(result.pages) == 1
    assert result.pages[0].status_code == 200

    assert len(result.network_requests) == 1
    assert result.network_requests[0].status == 200

    assert len(result.lighthouse_results) == 1
    assert result.lighthouse_results[0].performance == 95

    assert result.errors == []


def test_analyzer_collects_network_warnings():
    class SuccessfulCrawler:
        def crawl(self):
            return []

    class WarningNetwork:
        last_error = "Some network requests could not be completed."

        def monitor(self, url):
            return []

    class SuccessfulLighthouse:
        def analyze(self, url):
            return LighthouseResult(
                url=url,
                performance=95,
            )

    auditor = WebsiteAuditor(
        crawler=SuccessfulCrawler(),
        network_monitor=WarningNetwork(),
        lighthouse_analyzer=SuccessfulLighthouse(),
    )

    result = auditor.audit("https://example.com")

    assert result.warnings == [
        "Some network requests could not be completed."
    ]

    assert result.errors == []
