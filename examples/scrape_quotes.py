"""Runnable example: scrape paginated quotes asynchronously and export JSON + CSV."""

import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scraper import AsyncScraperClient, export_csv, export_json, extract_records


async def main() -> None:
    urls = [f"https://quotes.toscrape.com/page/{i}/" for i in (1, 2)]
    async with AsyncScraperClient(max_concurrency=3, requests_per_second=2.0) as client:
        pages = await client.fetch_many(urls)

    rows: list[dict[str, str]] = []
    for page in pages:
        if page.ok:
            rows.extend(extract_records(page.text, ".quote", {"text": ".text", "author": ".author"}))

    export_json(rows, "output/quotes.json")
    export_csv(rows, "output/quotes.csv")
    print(f"Exported {len(rows)} records to output/quotes.json and output/quotes.csv")


if __name__ == "__main__":
    asyncio.run(main())
