
"""High-level website audit orchestration."""

from collections.abc import Callable

from auditor.crawler import WebsiteCrawler
from auditor.lighthouse import LighthouseAnalyzer
from auditor.models import AuditResult
from auditor.network import NetworkMonitor


class WebsiteAuditor:
    """Coordinates crawling, browser monitoring, and Lighthouse analysis."""

    def __init__(
        self,
        max_pages: int = 50,
        max_depth: int = 3,
        timeout: int = 30,
        lighthouse_timeout: int = 180,
        crawler: WebsiteCrawler | None = None,
        network_monitor: NetworkMonitor | None = None,
        lighthouse_analyzer: LighthouseAnalyzer | None = None,
        progress_callback: Callable[[str], None] | None = None,
    ) -> None:
        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")

        if max_depth < 0:
            raise ValueError("max_depth must be non-negative")

        if timeout < 1:
            raise ValueError("timeout must be at least 1 second")

        if lighthouse_timeout < 1:
            raise ValueError(
                "lighthouse_timeout must be at least 1 second"
            )

        self.max_pages = max_pages
        self.max_depth = max_depth
        self.timeout = timeout
        self.lighthouse_timeout = lighthouse_timeout
        self.crawler = crawler
        self.network_monitor = network_monitor
        self.lighthouse_analyzer = lighthouse_analyzer
        self.progress_callback = progress_callback

    def _progress(self, message: str) -> None:
        if self.progress_callback:
            self.progress_callback(message)

    def audit(
        self,
        target_url: str,
        *,
        skip_crawl: bool = False,
        skip_network: bool = False,
        skip_lighthouse: bool = False,
    ) -> AuditResult:
        """Run the requested audit components and aggregate their results."""

        result = AuditResult(target_url=target_url)

        # 1. Crawl website pages
        if not skip_crawl:
            self._progress("Crawling internal pages...")

            crawler = self.crawler or WebsiteCrawler(
                target_url,
                max_pages=self.max_pages,
                max_depth=self.max_depth,
                timeout=self.timeout,
            )

            try:
                result.pages = crawler.crawl()

                for page in result.pages:
                    if page.error:
                        result.errors.append(
                            f"Crawl error for {page.url}: {page.error}"
                        )

            except Exception as error:
                result.errors.append(f"Crawl failed: {error}")

        # 2. Monitor network requests
        if not skip_network:
            self._progress("Monitoring browser network requests...")

            monitor = self.network_monitor or NetworkMonitor(
                timeout=self.timeout * 1000
            )

            try:
                result.network_requests = monitor.monitor(target_url)

                if getattr(monitor, "last_error", None):
                    result.warnings.append(
                        str(monitor.last_error)
                    )

            except Exception as error:
                result.errors.append(
                    f"Network monitoring failed: {error}"
                )

        # 3. Run Lighthouse analysis
        if not skip_lighthouse:
            self._progress("Running Lighthouse analysis...")

            lighthouse = self.lighthouse_analyzer or LighthouseAnalyzer(
                timeout=self.lighthouse_timeout
            )

            try:
                lighthouse_result = lighthouse.analyze(target_url)
                result.lighthouse_results.append(lighthouse_result)

            except Exception as error:
                result.errors.append(
                    f"Lighthouse failed: {error}"
                )

        self._progress("Audit complete.")

        return result
