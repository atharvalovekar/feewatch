"""End-to-end crawl of the demo shop. Needs a Playwright browser, so it runs in CI and is skipped elsewhere."""
import asyncio
import json
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.async_api")
ROOT = Path(__file__).resolve().parents[1]


def _browser_available() -> bool:
    async def probe():
        async with pw.async_playwright() as p:
            b = await p.chromium.launch(); await b.close()
    try:
        asyncio.run(probe()); return True
    except Exception:
        return False


@pytest.mark.skipif(not _browser_available(), reason="no Playwright browser installed")
def test_crawl_then_audit_demo_dark(tmp_path):
    from feewatch.audit import audit_folder
    from feewatch.crawler import crawl
    site = json.loads((ROOT / "sites/demo_dark.json").read_text())
    site["start_url"] = (ROOT / "demo_shop/dark").as_uri() + "/"
    site["steps"][1]["wait_s"] = 0
    asyncio.run(crawl(site, tmp_path / "run", pause_s=0))
    r = audit_folder(tmp_path / "run")
    assert "drip_pricing" in r["patterns_found"] and r["checkout_total"] == 322
