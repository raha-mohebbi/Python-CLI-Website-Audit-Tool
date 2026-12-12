
from auditor.crawler import WebsiteCrawler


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
