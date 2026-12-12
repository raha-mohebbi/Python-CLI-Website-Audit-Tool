
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PageResult:
    """Stores information about an audited webpage."""

    url: str
    status_code: Optional[int] = None
    final_url: Optional[str] = None
    title: Optional[str] = None
    load_time: Optional[float] = None
    page_size: Optional[int] = None
    error: Optional[str] = None
    links: list[str] = field(default_factory=list)


@dataclass
class NetworkRequest:
    """Stores information about a network request."""

    url: str
    method: str
    resource_type: str
    status: Optional[int] = None
    duration: Optional[float] = None
    request_size: Optional[int] = None
    response_size: Optional[int] = None
    content_type: Optional[str] = None
    failed: bool = False
    error: Optional[str] = None


@dataclass
class LighthouseResult:
    """Stores Lighthouse audit scores and metrics."""

    url: str
    performance: Optional[float] = None
    accessibility: Optional[float] = None
    best_practices: Optional[float] = None
    seo: Optional[float] = None
    metrics: dict[str, object] = field(default_factory=dict)
    audits: dict[str, object] = field(default_factory=dict)


@dataclass
class AuditResult:
    """Stores the complete result of a website audit."""

    target_url: str
    pages: list[PageResult] = field(default_factory=list)
    network_requests: list[NetworkRequest] = field(default_factory=list)
    lighthouse_results: list[LighthouseResult] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
