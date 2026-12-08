"""Unit tests for AsyncScraperClient, parser, rate limiter, and exporters."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import httpx

from scraper import AsyncScraperClient, export_csv, export_json, extract_links, extract_records


class ScraperEngineTests(unittest.IsolatedAsyncioTestCase):
    async def test_retries_transient_503_and_parses_html(self) -> None:
        calls = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            if calls == 1:
                return httpx.Response(503, text="Service Unavailable")
            html = """
            <html><body>
              <div class="item"><h2>Widget A</h2><span class="price">$19.99</span></div>
              <div class="item"><h2>Widget B</h2><span class="price">$29.50</span></div>
              <a href="/catalog/next">Next</a>
            </body></html>
            """
            return httpx.Response(200, text=html)

        transport = httpx.MockTransport(handler)
        async with AsyncScraperClient(
            max_concurrency=2,
            requests_per_second=50.0,
            max_retries=2,
            base_backoff=0.01,
            transport=transport,
        ) as client:
            res = await client.fetch("https://example.com/catalog")

        self.assertTrue(res.ok)
        self.assertEqual(calls, 2)

        records = extract_records(res.text, ".item", {"title": "h2", "price": ".price"})
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["title"], "Widget A")
        self.assertEqual(records[1]["price"], "$29.50")

        links = extract_links(res.text, "https://example.com/")
        self.assertEqual(links, ["https://example.com/catalog/next"])

    def test_exporters_write_valid_json_and_csv(self) -> None:
        rows = [{"sku": "A1", "price": 10.5}, {"sku": "B2", "price": 25.0}]
        with tempfile.TemporaryDirectory() as tmp:
            jpath = export_json(rows, Path(tmp) / "out.json")
            cpath = export_csv(rows, Path(tmp) / "out.csv")
            loaded = json.loads(jpath.read_text(encoding="utf-8"))
            csv_text = cpath.read_text(encoding="utf-8")
            self.assertEqual(loaded, rows)
            self.assertIn("sku,price", csv_text)
            self.assertIn("B2,25.0", csv_text)


if __name__ == "__main__":
    unittest.main()
