"""Playwright crawler: runs a scripted cart for one site and saves the HTML of each stage.

Guard rails:
- respects robots.txt for every URL it opens
- waits between steps (default 3 s) and never runs steps in parallel
- never signs in, never types payment details, and refuses to click anything
  that looks like it places or pays for an order
- stops at the bill summary, before payment
"""
from __future__ import annotations

import asyncio
import json
import re
import time
from pathlib import Path
from urllib import robotparser
from urllib.parse import urljoin, urlparse

FORBIDDEN_CLICK = re.compile(r"(place\s+order|pay\s+now|pay\s+₹|confirm\s+order|buy\s+now|complete\s+purchase|submit\s+order)", re.I)
UA = "FeeWatch/0.1 (research crawler; checkout transparency audit)"


def allowed(url: str) -> bool:
    if url.startswith("file://") or urlparse(url).hostname in {"localhost", "127.0.0.1"}:
        return True
    rp = robotparser.RobotFileParser()
    rp.set_url(urljoin(url, "/robots.txt"))
    try:
        rp.read()
    except Exception:
        return False
    return rp.can_fetch(UA, url)


async def crawl(site: dict, out_dir: Path, pause_s: float = 3.0) -> dict:
    from playwright.async_api import async_playwright  # imported here so offline use needs no browser

    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, str] = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await (await browser.new_context(user_agent=UA, locale="en-IN")).new_page()
        for step in site["steps"]:
            if "goto" in step:
                url = step["goto"] if "://" in step["goto"] else urljoin(site["start_url"], step["goto"])
                if not allowed(url):
                    raise PermissionError(f"robots.txt disallows {url}")
                await page.goto(url, wait_until="domcontentloaded")
            if step.get("reload"):
                time.sleep(step.get("wait_s", 5))
                await page.reload(wait_until="domcontentloaded")
            if "click" in step:
                el = page.locator(step["click"]).first
                label = (await el.inner_text()).strip()
                if FORBIDDEN_CLICK.search(label):
                    raise RuntimeError(f"Refusing to click '{label}': it may place or pay for an order")
                await el.click()
                await page.wait_for_load_state("domcontentloaded")
                if not allowed(page.url):
                    raise PermissionError(f"robots.txt disallows {page.url}")
            if "stage" in step:
                html = await page.content()
                (out_dir / f"{step['stage']}.html").write_text(html, encoding="utf-8")
                saved[step["stage"]] = page.url
            await asyncio.sleep(pause_s)
        await browser.close()
    meta = {"site": site["name"], "pages": saved, "user_added": site.get("user_added", []), "crawled_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta
