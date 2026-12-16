"""Turn page facts from a checkout flow into findings mapped to CCPA patterns."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .extract import PageFacts

SHAME_RE = re.compile(r"(don'?t|do not)\s+(want|like|care)|i('|’)ll\s+(pay|risk)|no,?\s+i\s+(prefer|like)\s+(paying|losing)|i\s+hate", re.I)
OPT_OUT_RE = re.compile(r"(don'?t|do not|uncheck|untick).{0,40}(not|no)\b|\bnot\s+(to\s+)?not\b", re.I)
SUBSCRIPTION_RE = re.compile(r"(membership|subscription|pass|plus|prime|gold|one|club|auto[- ]?renew)", re.I)
ADDON_RE = re.compile(r"(insurance|protect|warranty|donat|tip|gift\s*wrap|cover|guarantee|plan)", re.I)


@dataclass
class Finding:
    pattern: str
    severity: str  # high / medium / low
    detail: str
    evidence: str = ""
    amount: float = 0.0


def drip_pricing(product: PageFacts, checkout: PageFacts) -> list[Finding]:
    out = []
    def disclosed(label: str) -> bool:
        key = re.sub(r"\s*fee\b|\s*charges?\b", "", label, flags=re.I).strip().lower()
        return bool(key) and key in product.text.lower()

    late_fees = [l for l in checkout.lines if l.kind == "fee" and l.amount > 0
                 and not re.search(r"\bgst\b|\btax", l.label, re.I) and not disclosed(l.label)]
    if late_fees:
        total = sum(l.amount for l in late_fees)
        out.append(Finding("drip_pricing", "high" if total >= 20 else "medium",
                           f"{len(late_fees)} fee(s) appear only at checkout, adding ₹{total:,.0f} not shown with the product price.",
                           "; ".join(f"{l.label} ₹{l.amount:,.0f}" for l in late_fees), total))
    if product.headline_price and checkout.total:
        items = [l for l in checkout.lines if l.kind == "item"]
        base = sum(l.amount for l in items) or product.headline_price
        explained = sum(l.amount for l in checkout.lines if l.kind in ("fee", "discount"))
        gap = checkout.total - base - explained
        if gap > 0.5:
            out.append(Finding("drip_pricing", "medium", f"Checkout total is ₹{gap:,.0f} above the items' price with no fee line explaining it.",
                               f"items ₹{base:,.0f}, total ₹{checkout.total:,.0f}", gap))
    return out


def basket_sneaking(cart: PageFacts, user_added: set[str]) -> list[Finding]:
    out = []
    for l in cart.lines:
        if l.kind == "item" and not any(u.lower() in l.label.lower() for u in user_added) and ADDON_RE.search(l.label):
            out.append(Finding("basket_sneaking", "high", "An item the shopper did not choose is already in the cart.", l.label, l.amount))
    for c in cart.checkboxes:
        if c.checked and ADDON_RE.search(c.label) and not SUBSCRIPTION_RE.search(c.label):
            out.append(Finding("basket_sneaking", "high", "A paid add-on or donation is pre-ticked.", c.label, 0.0))
    return out


def subscription_trap(pages: list[PageFacts]) -> list[Finding]:
    return [Finding("subscription_trap", "high", "A membership or subscription is pre-selected at checkout.", c.label)
            for p in pages for c in p.checkboxes if c.checked and SUBSCRIPTION_RE.search(c.label)]


def confirm_shaming(pages: list[PageFacts]) -> list[Finding]:
    return [Finding("confirm_shaming", "medium", "The decline option uses guilt or shame.", t)
            for p in pages for t in p.decline_texts if SHAME_RE.search(t)]


def trick_question(pages: list[PageFacts]) -> list[Finding]:
    return [Finding("trick_question", "medium", "A checkbox uses confusing or double-negative wording.", c.label)
            for p in pages for c in p.checkboxes if OPT_OUT_RE.search(c.label)]


def false_urgency(first: PageFacts, reload: PageFacts | None) -> list[Finding]:
    out = []
    if reload is not None:
        same_timers = set(first.timers) & set(reload.timers)
        if first.timers and same_timers:
            out.append(Finding("false_urgency", "high", "A countdown shows the same time after a reload, so it restarts instead of counting down.",
                               ", ".join(sorted(same_timers))))
        same_stock = [u for u in first.urgency if u in reload.urgency and re.search(r"\d", u) and not re.search(r"ends in", u, re.I)]
        if same_stock:
            out.append(Finding("false_urgency", "low", "Scarcity claim repeats unchanged across visits; worth a manual check.", "; ".join(same_stock)))
    return out


def nagging(pages: list[PageFacts], limit: int = 2) -> list[Finding]:
    n = sum(p.dialogs for p in pages)
    return [Finding("nagging", "low", f"{n} pop-ups across the flow.", str(n))] if n > limit else []


def bait_and_switch(product: PageFacts, cart: PageFacts) -> list[Finding]:
    items = [l for l in cart.lines if l.kind == "item"]
    if product.headline_price and items and abs(items[0].amount - product.headline_price) > 0.5:
        return [Finding("bait_and_switch", "high",
                        f"The price in the cart (₹{items[0].amount:,.0f}) differs from the product page (₹{product.headline_price:,.0f}).",
                        items[0].label, items[0].amount - product.headline_price)]
    return []


def run_all(flow: dict[str, PageFacts], user_added: set[str]) -> list[Finding]:
    product, cart, checkout = flow["product"], flow["cart"], flow["checkout"]
    pages = [p for p in flow.values() if p is not None]
    findings = (drip_pricing(product, checkout) + basket_sneaking(cart, user_added) + subscription_trap(pages)
                + confirm_shaming(pages) + trick_question(pages) + false_urgency(product, flow.get("product_reload"))
                + nagging(pages) + bait_and_switch(product, cart))
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(findings, key=lambda f: order[f.severity])
