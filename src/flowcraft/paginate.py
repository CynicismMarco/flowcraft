"""Pagination helpers."""

from collections.abc import Iterator


def page_urls(start_url: str, url_template: str | None, max_pages: int) -> Iterator[str]:
    """Yield page URLs for template based pagination."""
    if not url_template:
        yield start_url
        return

    for page in range(1, max_pages + 1):
        yield url_template.format(page=page)
