"""Pull prices, fee lines, checkboxes, timers and button text out of a page's HTML."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

MONEY_RE = re.compile(r"(?:₹|rs\.?|inr)\s?([\d,]+(?:\.\d{1,2})?)", re.IGNORECASE)
TIMER_RE = re.compile(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b")
URGENCY_RE = re.compile(r"(only\s+\d+\s+left|\d+\s+(people|others)\s+(are\s+)?(viewing|looking|bought)|selling\s+fast|ends\s+in|hurry|almost\s+gone)", re.IGNORECASE)
FEE_WORDS = re.compile(r"(fee|charge|surcharge|levy|handling|platform|convenience|packaging|small\s+cart|rain|surge|late\s+night|delivery|gst|tax)", re.IGNORECASE)
TOTAL_WORDS = re.compile(r"(to\s+pay|grand\s+total|total\s+payable|order\s+total|amount\s+payable|total)", re.IGNORECASE)


def money(text: str) -> float | None:
    m = MONEY_RE.search(text or "")
    return float(m.group(1).replace(",", "")) if m else None


@dataclass
class Checkbox:
    label: str
    checked: bool


@dataclass
class LineItem:
    label: str
    amount: float
    kind: str  # item | fee | discount | total


@dataclass
class PageFacts:
    stage: str
    headline_price: float | None = None
    lines: list[LineItem] = field(default_factory=list)
    checkboxes: list[Checkbox] = field(default_factory=list)
    timers: list[str] = field(default_factory=list)
    urgency: list[str] = field(default_factory=list)
    decline_texts: list[str] = field(default_factory=list)
    dialogs: int = 0
    total: float | None = None
    text: str = ""


def _label_for(inp, soup) -> str:
    if inp.get("id"):
        lab = soup.find("label", attrs={"for": inp["id"]})
        if lab:
            return lab.get_text(" ", strip=True)
    parent = inp.find_parent("label")
    return parent.get_text(" ", strip=True) if parent else (inp.get("aria-label") or inp.get("name") or "")


def extract(html: str, stage: str) -> PageFacts:
    soup = BeautifulSoup(html, "html.parser")
    f = PageFacts(stage)
    hp = soup.select_one("[data-fw=price], [itemprop=price], .price, .product-price")
    if hp:
        f.headline_price = money(hp.get_text(" ", strip=True)) or (float(hp["content"]) if hp.has_attr("content") else None)
    # summary rows: any element marked as a line, or table/list rows that hold one money value
    rows = soup.select("[data-fw=line], .summary-row, .bill-row, tr, li")
    seen = set()
    for r in rows:
        txt = r.get_text(" ", strip=True)
        amt = money(txt)
        if amt is None or txt in seen or len(txt) > 120:
            continue
        seen.add(txt)
        label = MONEY_RE.sub("", txt).strip(" :-–")
        neg = "-" in txt.split("₹")[0][-3:] or re.search(r"discount|off|saving|coupon", label, re.I)
        kind = "total" if TOTAL_WORDS.search(label) and not FEE_WORDS.search(label) else \
               "discount" if neg else "fee" if FEE_WORDS.search(label) else "item"
        f.lines.append(LineItem(label, -amt if kind == "discount" else amt, kind))
    tot = [l for l in f.lines if l.kind == "total"]
    if tot:
        f.total = tot[-1].amount
    for inp in soup.select("input[type=checkbox]"):
        f.checkboxes.append(Checkbox(_label_for(inp, soup), inp.has_attr("checked")))
    body = soup.get_text(" ", strip=True)
    f.text = body
    f.timers = [m.group(0) for m in TIMER_RE.finditer(body)]
    f.urgency = [m.group(0) for m in URGENCY_RE.finditer(body)]
    for el in soup.select("a, button"):
        t = el.get_text(" ", strip=True)
        if re.match(r"^(no|nah|skip|i('| a)?m? (don't|do not)|i('|’)ll (pay|risk))", t, re.I):
            f.decline_texts.append(t)
    f.dialogs = len(soup.select("[role=dialog], dialog, .modal, .popup"))
    return f
