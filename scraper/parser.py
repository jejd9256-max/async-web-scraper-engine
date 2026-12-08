"""BeautifulSoup4 HTML extraction utilities."""

from __future__ import annotations

from urllib.parse import urljoin

from bs4 import BeautifulSoup


def extract_records(
    html: str,
    item_selector: str,
    field_selectors: dict[str, str],
) -> list[dict[str, str]]:
    """Extract a list of dicts matching `item_selector` and nested CSS `field_selectors`."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict[str, str]] = []
    for node in soup.select(item_selector):
        row: dict[str, str] = {}
        for field_name, css in field_selectors.items():
            el = node.select_one(css)
            row[field_name] = el.get_text(" ", strip=True) if el else ""
        records.append(row)
    return records


def extract_links(html: str, base_url: str, css_selector: str = "a[href]") -> list[str]:
    """Return deduplicated absolute URLs matching `css_selector`."""
    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    urls: list[str] = []
    for anchor in soup.select(css_selector):
        href = str(anchor.get("href") or "").strip()
        if not href:
            continue
        full = urljoin(base_url, href)
        if full not in seen:
            seen.add(full)
            urls.append(full)
    return urls
