
from collections import deque
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup

from auditor.models import PageResult


class WebsiteCrawler:
    """Crawls internal pages of a website."""

    def __init__(
        self,
        start_url: str,
        max_pages: int = 50,
        max_depth: int = 3,
        timeout: int = 15,
    ):
        self.start_url = self.normalize_url(start_url)
        self.max_pages = max_pages
        self.max_depth = max_depth
        self.timeout = timeout

        self.domain = urlparse(self.start_url).netloc.lower()
        self.visited = set()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "WebsiteAuditTool/1.0"
        })

    @staticmethod
    def normalize_url(url: str) -> str:
        """Removes fragments and normalizes URLs."""
        url, _ = urldefrag(url)
        parsed = urlparse(url)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        if netloc.endswith(":80") and scheme == "http":
            netloc = netloc[:-3]
        elif netloc.endswith(":443") and scheme == "https":
            netloc = netloc[:-4]
        path = parsed.path or "/"
        if path != "/":
            path = path.rstrip("/")
        return parsed._replace(
            scheme=scheme,
            netloc=netloc,
            path=path,
            fragment="",
        ).geturl()

    def is_internal(self, url: str) -> bool:
        """Checks whether a URL belongs to the target domain."""
        parsed = urlparse(url)
        return (
            parsed.scheme in ("http", "https")
            and parsed.netloc.lower() == self.domain
        )

    def extract_links(self, html: str, current_url: str) -> list[str]:
        """Extracts unique internal links from HTML."""
        soup = BeautifulSoup(html, "html.parser")
        links = set()
        for tag in soup.find_all("a", href=True):
            href = tag.get("href")
            if not href:
                continue
            absolute_url = urljoin(current_url, href.strip())
            normalized_url = self.normalize_url(absolute_url)
            if self.is_internal(normalized_url):
                links.add(normalized_url)
        return sorted(links)

    def crawl(self) -> list[PageResult]:
        """Crawls the website using breadth-first search."""
        queue = deque([(self.start_url, 0)])
        results = []
        try:
            while queue and len(results) < self.max_pages:
                current_url, depth = queue.popleft()
                if current_url in self.visited:
                    continue
                if depth > self.max_depth:
                    continue
                self.visited.add(current_url)
                try:
                    response = self.session.get(
                        current_url,
                        timeout=self.timeout,
                        allow_redirects=True,
                    )
                    final_url = self.normalize_url(response.url)
                    if self.is_internal(final_url):
                        self.visited.add(final_url)
                    content_type = response.headers.get("Content-Type", "").lower()
                    html = response.text if "text/html" in content_type else ""
                    links = self.extract_links(html, final_url) if html else []
                    page = PageResult(
                        url=current_url,
                        status_code=response.status_code,
                        final_url=final_url,
                        title=self.extract_title(html),
                        load_time=response.elapsed.total_seconds(),
                        page_size=len(response.content),
                        links=links,
                    )
                    results.append(page)
                    if depth < self.max_depth and self.is_internal(final_url):
                        for link in links:
                            if link not in self.visited:
                                queue.append((link, depth + 1))
                except requests.RequestException as error:
                    results.append(
                        PageResult(
                            url=current_url,
                            error=str(error),
                        )
                    )
        finally:
            self.session.close()
        return results

    @staticmethod
    def extract_title(html: str) -> str | None:
        """Extracts the page title."""

        if not html:
            return None

        soup = BeautifulSoup(html, "html.parser")
        title = soup.find("title")

        return title.get_text(strip=True) if title else None
