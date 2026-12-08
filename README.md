# Async Web Scraper Engine (`httpx` + `BeautifulSoup4`)

Modular asynchronous Python scraping framework with bounded concurrency, per-host rate limiting, exponential backoff retries (`429` / `5xx`), structured CSS extraction, and atomic JSON/CSV export.

## Features
- **Bounded Async Concurrency:** Uses `asyncio.Semaphore` + `httpx.AsyncClient` connection pooling for high throughput without overwhelming target servers.
- **Per-Host Rate Limiting:** Enforces configurable minimum request intervals per domain.
- **Resilient Retries:** Automatically retries `429`, `5xx`, and transient transport timeouts with exponential jittered backoff (honoring `Retry-After` headers).
- **Clean Parsing & Export:** Declarative CSS extraction with `BeautifulSoup4` and atomic `JSON` / `CSV` writers.

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python examples/scrape_quotes.py
```

## Example Usage
```python
import asyncio
from scraper.client import AsyncScraperClient
from scraper.parser import extract_records
from scraper.exporter import export_json, export_csv

async def main():
    urls = ["https://quotes.toscrape.com/page/1/", "https://quotes.toscrape.com/page/2/"]
    async with AsyncScraperClient(max_concurrency=4, requests_per_second=2.0) as client:
        pages = await client.fetch_many(urls)

    rows = []
    for page in pages:
        if page.ok:
            rows.extend(extract_records(page.text, ".quote", {"text": ".text", "author": ".author"}))

    export_json(rows, "output/quotes.json")
    export_csv(rows, "output/quotes.csv")

asyncio.run(main())
```

## Running Tests
```bash
python -m unittest discover -s tests -v
```

---
Built by **ExecSys** — Custom Python web scrapers, Playwright anti-bot pipelines, and data extraction APIs delivered in 24–48 hours.
