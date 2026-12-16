# FeeWatch

[![CI](https://github.com/atharvalovekar/feewatch/actions/workflows/ci.yml/badge.svg)](https://github.com/atharvalovekar/feewatch/actions/workflows/ci.yml)

Python 3.12 · Playwright · BeautifulSoup

**Find hidden fees and dark patterns in Indian e-commerce and quick-commerce checkouts.**

India's e-retail market was about $60B in 2024 and is projected at $170–190B by 2030, with quick commerce growing over 40% a year (Bain & Flipkart). Fees that appear only at checkout (platform, handling, small-cart, rain fees) have grown with it. The Central Consumer Protection Authority (CCPA) named 13 dark patterns in its 2023 guidelines, asked platforms to self-audit in June 2025, and fined nine platforms in Aug 2026. There is still no public, repeatable way to measure how a checkout behaves. FeeWatch is one.

## What it does
1. **Crawls** a scripted product → cart → bill-summary flow with Playwright (public pages only, robots.txt respected, never signs in or pays), reloading the product page to test countdowns.
2. **Extracts** prices, fee lines, totals, checkboxes, timers, scarcity claims, decline-button wording and pop-ups.
3. **Detects** 8 of the 13 CCPA patterns automatically:

| CCPA pattern | Signal |
|---|---|
| Drip pricing | Fees on the bill that were not shown with the product; unexplained gap between items and total |
| Basket sneaking | Add-ons or donations in the cart, or pre-ticked, that the shopper didn't choose |
| Subscription trap | Membership or auto-renewing plan pre-selected |
| False urgency | Countdown that shows the same time after a reload; unchanged scarcity claims |
| Confirm shaming | Guilt-tripping decline text ("No, I'll pay full price") |
| Trick question | Double-negative checkbox wording |
| Nagging | Repeated pop-ups across the flow |
| Bait and switch | Cart price differs from the product page |

4. **Reports:** a one-page HTML audit per brand and a benchmark CSV across brands.

## Example (built-in demo shops)
| | Listed price | Amount to pay | Findings |
|---|---|---|---|
| `demo_dark` | ₹249 | ₹322 (+29.3%) | drip pricing (₹54 of late fees), basket sneaking, subscription trap, confirm shaming, trick question, false urgency, nagging |
| `demo_clean` | ₹249 | ₹274 (delivery fee shown up front) | none |

See `examples/reports/demo_dark.html`.

## Run it
```bash
pip install -r requirements.txt
python -m playwright install chromium
feewatch crawl sites/demo_dark.json --out runs/demo_dark     # or: python -m feewatch.cli ...
feewatch audit runs/demo_dark --report-dir reports
pytest -q
```
To audit a real site, copy `sites/TEMPLATE.json`, fill in the public product URL and selectors, and run it one site at a time.

## Go-to-market pilot
`gtm/` holds the pilot plan, an outreach draft and a tracking sheet for turning audits into conversations with brands.

## Limits
- Indicators for review, not legal findings. Every finding should be checked by a person before it is shared.
- 5 of the 13 patterns (forced action, disguised ads, SaaS billing, rogue malware, interface interference) need manual review.
- Site layouts vary; each site needs its own selectors in a small JSON file.
