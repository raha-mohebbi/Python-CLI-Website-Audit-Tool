
from auditor.network import NetworkMonitor


class FakeResponse:
    def __init__(self, status, headers):
        self.status = status
        self.headers = headers


class FakeRequest:
    def __init__(self, url, method="GET", status=200):
        self.url = url
        self.method = method
        self.resource_type = "fetch"
        self.headers = {"content-length": "100"}
        self.failure = None
        self.timing = {"responseEnd": 500}
        self._response = FakeResponse(
            status,
            {
                "content-type": "application/json",
                "content-length": "200",
            },
        )

    def response(self):
        return self._response


def test_duplicate_urls_are_tracked_independently():
    monitor = NetworkMonitor()

    first_request = FakeRequest(
        "https://example.com/api/products",
        status=200,
    )

    second_request = FakeRequest(
        "https://example.com/api/products",
        status=404,
    )

    monitor._on_request(first_request)
    monitor._on_request(second_request)

    monitor._on_request_finished(first_request)
    monitor._on_request_finished(second_request)

    assert len(monitor.requests) == 2

    assert monitor.requests[0].status == 200
    assert monitor.requests[1].status == 404

    assert monitor.requests[0].response_size == 200
    assert monitor.requests[1].response_size == 200


def test_failed_request_is_marked_correctly():
    monitor = NetworkMonitor()

    request = FakeRequest("https://example.com/api/products")
    request.failure = "Connection refused"

    monitor._on_request(request)
    monitor._on_request_failed(request)

    assert len(monitor.requests) == 1
    assert monitor.requests[0].failed is True
    assert monitor.requests[0].error == "Connection refused"


def test_request_duration_is_converted_to_seconds():
    monitor = NetworkMonitor()

    assert monitor._calculate_duration(
        {"responseEnd": 1500}
    ) == 1.5


def test_request_duration_returns_none_when_unavailable():
    monitor = NetworkMonitor()

    assert monitor._calculate_duration(
        {"responseEnd": -1}
    ) is None

    assert monitor._calculate_duration({}) is None
