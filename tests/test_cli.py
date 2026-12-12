
import argparse

import pytest

from main import (
    build_parser,
    non_negative_int,
    positive_int,
    validate_url,
)


def test_cli_argument_validation():
    parser = build_parser()

    args = parser.parse_args(
        [
            "https://example.com",
            "--max-pages",
            "5",
            "--max-depth",
            "2",
        ]
    )

    assert args.target_url == "https://example.com"
    assert args.max_pages == 5
    assert args.max_depth == 2


def test_cli_default_values():
    parser = build_parser()
    args = parser.parse_args(["https://example.com"])

    assert args.max_pages == 50
    assert args.max_depth == 3
    assert args.timeout == 30
    assert args.output == "reports"


@pytest.mark.parametrize(
    "url",
    [
        "example.com",
        "ftp://example.com",
        "",
        "https://",
    ],
)
def test_invalid_urls(url):
    with pytest.raises(argparse.ArgumentTypeError):
        validate_url(url)


def test_valid_url_with_whitespace():
    assert validate_url("  https://example.com  ") == (
        "https://example.com"
    )


@pytest.mark.parametrize(
    "value, expected",
    [
        ("1", 1),
        ("5", 5),
        ("100", 100),
    ],
)
def test_positive_int_valid_values(value, expected):
    assert positive_int(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "0",
        "-1",
        "abc",
    ],
)
def test_positive_int_invalid_values(value):
    with pytest.raises(argparse.ArgumentTypeError):
        positive_int(value)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("0", 0),
        ("1", 1),
        ("5", 5),
    ],
)
def test_non_negative_int_valid_values(value, expected):
    assert non_negative_int(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "-1",
        "abc",
    ],
)
def test_non_negative_int_invalid_values(value):
    with pytest.raises(argparse.ArgumentTypeError):
        non_negative_int(value)
