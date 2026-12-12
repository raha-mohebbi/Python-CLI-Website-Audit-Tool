
from playwright.sync_api import sync_playwright
from auditor.models import NetworkRequest


class NetworkMonitor:
    """Monitors network requests made by a webpage."""

    def __init__(self, timeout: int = 30000):
        self.timeout = timeout
        self.requests: list[NetworkRequest] = []
        self.last_error: str | None = None
        self._request_map = {}

    def monitor(self, url: str) -> list[NetworkRequest]:
        """Collects network activity while loading a webpage."""
        self.requests = []
        self._request_map = {}
        self.last_error = None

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
                        wait_until="domcontentloaded",
                        timeout=self.timeout,
                    )

                    try:
                        page.wait_for_timeout(min(2000, self.timeout))
                    except Exception as error:
                        self.last_error = (
                            f"Browser page wait failed: {error}"
                        )

                except Exception as error:
                    self.last_error = (
                        f"Browser navigation failed: {error}"
                    )

            finally:
                browser.close()

        return self.requests

    def _on_request(self, request):
        """Records a new outgoing request."""
        request_size = request.headers.get("content-length")

        network_request = NetworkRequest(
            url=request.url,
            method=request.method,
            resource_type=request.resource_type,
            request_size=(
                int(request_size)
                if request_size and request_size.isdigit()
                else None
            ),
        )

        self.requests.append(network_request)
        self._request_map[request] = network_request

    def _on_request_finished(self, request):
        """Updates a request after it finishes."""
        item = self._request_map.get(request)

        if item is None:
            return

        try:
            response = request.response()

            if response:
                item.status = response.status
                item.content_type = response.headers.get("content-type")

                size = response.headers.get("content-length")
                item.response_size = (
                    int(size) if size and size.isdigit() else None
                )

            item.duration = self._calculate_duration(request.timing)

        except Exception as error:
            item.error = f"Could not inspect response: {error}"

    def _on_request_failed(self, request):
        """Marks requests that failed."""
        item = self._request_map.get(request)

        if item is None:
            return

        item.failed = True
        item.error = request.failure

    def _calculate_duration(self, timing):
        """Calculates request duration in seconds."""
        end = timing.get("responseEnd")

        if end is None or end < 0:
            return None

        return end / 1000
