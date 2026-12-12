
from auditor.crawler import WebsiteCrawler
from collections import deque
from unittest.mock import Mock


def test_normalize_url():
    url = "HTTPS://EXAMPLE.COM/about/#contact"

    result = WebsiteCrawler.normalize_url(url)

    assert result == "https://example.com/about"


def test_is_internal():
    crawler = WebsiteCrawler("https://example.com")

    assert crawler.is_internal("https://example.com/about")
    assert crawler.is_internal("http://example.com/contact")
    assert not crawler.is_internal("https://google.com")
    assert not crawler.is_internal("mailto:test@example.com")


def test_extract_links():
    crawler = WebsiteCrawler("https://example.com")

    html = """
    <html>
        <body>
            <a href="/about">About</a>
            <a href="https://example.com/contact">Contact</a>
            <a href="https://google.com">Google</a>
            <a href="/about">About Again</a>
        </body>
    </html>
    """

    links = crawler.extract_links(
        html,
        "https://example.com"
    )

    assert links == [
        "https://example.com/about",
        "https://example.com/contact",
    ]


def test_crawl_honors_max_pages_and_duplicate_urls():
    crawler = WebsiteCrawler("https://example.com", max_pages=2, max_depth=2)

    response = Mock()
    response.url = "https://example.com/"
    response.status_code = 200
    response.headers = {"Content-Type": "text/html"}
    response.text = '<a href="/about">About</a><a href="/about#team">Team</a>'
    response.content = response.text.encode()
    response.elapsed.total_seconds.return_value = 0.1
    crawler.session.get = Mock(return_value=response)

    pages = crawler.crawl()

    assert len(pages) == 2
    assert crawler.session.get.call_count == 2

def test_normalize_default_ports():
    assert (
        WebsiteCrawler.normalize_url("http://example.com:80/about")
        == "http://example.com/about"
    )

    assert (
        WebsiteCrawler.normalize_url("https://example.com:443/about")
        == "https://example.com/about"
    )