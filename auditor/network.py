
from playwright.sync_api import sync_playwright

from auditor.models import NetworkRequest


class NetworkMonitor:
    """Monitors network requests made by a webpage."""

    def __init__(self, timeout: int = 30000):
        self.timeout = timeout
        self.requests: list[NetworkRequest] = []

    def monitor(self, url: str) -> list[NetworkRequest]:
        """Collects network activity while loading a webpage."""

        self.requests = []

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel="chrome",
                headless=True,
            )

            try:
                page = browser.new_page()

                page.on("request", self._on_request)
                page.on("requestfinished", self._on_request_finished)
                page.on("requestfailed", self._on_request_failed)

                try:
                    page.goto(
                        url,
                        wait_until="networkidle",
                        timeout=self.timeout,
                    )
                except Exception:
                    # Keep requests collected before navigation timed out.
                    pass

            finally:
                browser.close()

        return self.requests

    def _on_request(self, request):
        """Records a new outgoing request."""

        self.requests.append(
            NetworkRequest(
                url=request.url,
                method=request.method,
                resource_type=request.resource_type,
            )
        )

    def _on_request_finished(self, request):
        """Updates a request after it finishes."""

        for item in reversed(self.requests):
            if item.url == request.url and item.status is None:
                try:
                    response = request.response()

                    if response:
                        item.status = response.status
                        item.content_type = response.headers.get(
                            "content-type"
                        )

                        size = response.headers.get("content-length")
                        item.response_size = (
                            int(size) if size and size.isdigit() else None
                        )

                    item.duration = self._calculate_duration(request.timing)

                except Exception:
                    pass

                break

    def _on_request_failed(self, request):
        """Marks requests that failed."""

        for item in reversed(self.requests):
            if item.url == request.url and item.status is None:
                item.failed = True
                item.error = request.failure
                break

    def _calculate_duration(self, timing):
        """Calculates request duration in seconds."""

        end = timing.get("responseEnd")

        if end is None or end < 0:
            return None

        return end / 1000
