from auditor.models import PageResult


def test_page_result_defaults():
    page = PageResult(url="https://example.com")

    assert page.url == "https://example.com"
    assert page.status_code is None
    assert page.title is None
    assert page.links == []