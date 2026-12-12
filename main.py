
#!/usr/bin/env python3
"""Command-line interface for the Post-Deployment Analyzer."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse

from auditor.analyzer import WebsiteAuditor
from auditor.reports import (
    generate_html_report,
    generate_json_report,
    generate_reports,
)

try:
    from rich.console import Console
    from rich.table import Table

    RICH_AVAILABLE = True
except ImportError:
    Console = None
    Table = None
    RICH_AVAILABLE = False


METRIC_LABELS = {
    "first-contentful-paint": "First Contentful Paint",
    "largest-contentful-paint": "Largest Contentful Paint",
    "speed-index": "Speed Index",
    "total-blocking-time": "Total Blocking Time",
    "cumulative-layout-shift": "Cumulative Layout Shift",
    "interaction-to-next-paint": "Interaction to Next Paint",
}


def validate_url(value: str) -> str:
    """Validate and normalize a target URL supplied by the CLI."""
    value = value.strip()
    parsed = urlparse(value)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise argparse.ArgumentTypeError(
            "URL must be an absolute HTTP or HTTPS URL "
            "(for example, https://example.com)"
        )

    return value


def positive_int(value: str) -> int:
    """Argparse converter for positive integer values."""
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "value must be an integer"
        ) from error

    if number < 1:
        raise argparse.ArgumentTypeError(
            "value must be at least 1"
        )

    return number


def non_negative_int(value: str) -> int:
    """Argparse converter for non-negative integer values."""
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "value must be an integer"
        ) from error

    if number < 0:
        raise argparse.ArgumentTypeError(
            "value must be zero or greater"
        )

    return number


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description=(
            "Crawl and audit a deployed website "
            "with network monitoring and Lighthouse."
        ),
    )

    parser.add_argument(
        "target_url",
        type=validate_url,
        help="HTTP or HTTPS website URL",
    )
    parser.add_argument(
        "--max-pages",
        type=positive_int,
        default=50,
    )
    parser.add_argument(
        "--max-depth",
        type=non_negative_int,
        default=3,
    )
    parser.add_argument(
        "--timeout",
        type=positive_int,
        default=30,
        help="component timeout in seconds",
    )
    parser.add_argument(
        "--output",
        default="reports",
        help="report file or directory",
    )
    parser.add_argument("--skip-crawl", action="store_true")
    parser.add_argument("--skip-network", action="store_true")
    parser.add_argument("--skip-lighthouse", action="store_true")
    parser.add_argument("--verbose", action="store_true")

    return parser


def display_result(result, verbose: bool = False) -> None:
    """Display audit summaries in a terminal."""
    if not RICH_AVAILABLE:
        print(f"Target URL: {result.target_url}")
        print(f"Pages crawled: {len(result.pages)}")
        print(f"Network requests: {len(result.network_requests)}")

        failed_count = sum(
            1 for request in result.network_requests if request.failed
        )
        print(f"Failed requests: {failed_count}")

        for lighthouse in result.lighthouse_results:
            print(
                "Lighthouse: "
                f"performance={lighthouse.performance}, "
                f"accessibility={lighthouse.accessibility}, "
                f"best-practices={lighthouse.best_practices}, "
                f"seo={lighthouse.seo}"
            )

        for message in result.errors:
            print(f"ERROR: {message}", file=sys.stderr)

        for message in result.warnings:
            print(f"WARNING: {message}", file=sys.stderr)

        if verbose:
            for page in result.pages:
                print(
                    f"Page: {page.url} "
                    f"status={page.status_code} "
                    f"error={page.error}"
                )

        return

    console = Console()
    console.print(f"[bold cyan]Target URL:[/] {result.target_url}")

    summary = Table(title="Audit Summary")
    summary.add_column("Metric")
    summary.add_column("Value")

    summary.add_row("Pages crawled", str(len(result.pages)))

    status_counts: dict[str, int] = {}

    for page in result.pages:
        key = (
            str(page.status_code)
            if page.status_code is not None
            else "error"
        )
        status_counts[key] = status_counts.get(key, 0) + 1

    summary.add_row(
        "HTTP status codes",
        ", ".join(
            f"{code}: {count}"
            for code, count in sorted(status_counts.items())
        ),
    )

    summary.add_row(
        "Network requests",
        str(len(result.network_requests)),
    )

    failed_count = sum(
        1 for request in result.network_requests if request.failed
    )

    summary.add_row("Failed requests", str(failed_count))
    console.print(summary)

    if result.lighthouse_results:
        lighthouse_table = Table(title="Lighthouse")
        lighthouse_table.add_column("Category")
        lighthouse_table.add_column("Score / Value")

        for lighthouse in result.lighthouse_results:
            for name, score in (
                ("Performance", lighthouse.performance),
                ("Accessibility", lighthouse.accessibility),
                ("Best Practices", lighthouse.best_practices),
                ("SEO", lighthouse.seo),
            ):
                lighthouse_table.add_row(
                    name,
                    "-" if score is None else f"{score:.1f}",
                )

            for key, value in lighthouse.metrics.items():
                label = METRIC_LABELS.get(key, key)

                lighthouse_table.add_row(
                    label,
                    str(value),
                )

        console.print(lighthouse_table)

    if result.errors:
        console.print("[bold red]Errors[/]")
        for message in result.errors:
            console.print(f"[red]- {message}[/]")

    if result.warnings:
        console.print("[bold yellow]Warnings[/]")
        for message in result.warnings:
            console.print(f"[yellow]- {message}[/]")

    if verbose:
        pages = Table(title="Crawled Pages")
        pages.add_column("URL")
        pages.add_column("Status")
        pages.add_column("Title")
        pages.add_column("Error")

        for page in result.pages:
            pages.add_row(
                page.url,
                "-" if page.status_code is None else str(page.status_code),
                page.title or "-",
                page.error or "-",
            )

        console.print(pages)


def main(argv: list[str] | None = None) -> int:
    """Run the CLI application."""
    parser = build_parser()
    args = parser.parse_args(argv)

    console = Console() if RICH_AVAILABLE else None

    def progress(message: str) -> None:
        if args.verbose:
            if console:
                console.print(f"[blue]{message}[/]")
            else:
                print(message)

    auditor = WebsiteAuditor(
        max_pages=args.max_pages,
        max_depth=args.max_depth,
        timeout=args.timeout,
        progress_callback=progress,
    )

    result = auditor.audit(
        args.target_url,
        skip_crawl=args.skip_crawl,
        skip_network=args.skip_network,
        skip_lighthouse=args.skip_lighthouse,
    )

    display_result(result, verbose=args.verbose)

    try:
        output_path = Path(args.output)

        if output_path.suffix.lower() == ".json":
            path = generate_json_report(
                result,
                output_path.parent,
                output_path=output_path,
            )
            print(f"JSON report: {path}")

        elif output_path.suffix.lower() == ".html":
            path = generate_html_report(
                result,
                output_path.parent,
                output_path=output_path,
            )
            print(f"HTML report: {path}")

        else:
            json_path, html_path = generate_reports(
                result,
                output_path,
            )
            print(f"JSON report: {json_path}")
            print(f"HTML report: {html_path}")

    except OSError as error:
        print(
            f"ERROR: Could not write report: {error}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
