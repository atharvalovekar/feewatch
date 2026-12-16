"""Audit a saved flow (a folder of stage HTML files) and build reports."""
from __future__ import annotations

import csv
import html
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from .detectors import Finding, run_all
from .extract import extract
from .patterns import AUTOMATED, CCPA_PATTERNS

STAGES = ["product", "product_reload", "cart", "checkout"]


def audit_folder(folder: Path, user_added: list[str] | None = None) -> dict:
    folder = Path(folder)
    meta = json.loads((folder / "meta.json").read_text()) if (folder / "meta.json").exists() else {"site": folder.name}
    ua = set(user_added or meta.get("user_added", []))
    flow = {s: (extract((folder / f"{s}.html").read_text(encoding="utf-8"), s) if (folder / f"{s}.html").exists() else None)
            for s in STAGES}
    if not all(flow[s] for s in ("product", "cart", "checkout")):
        raise FileNotFoundError(f"{folder} needs product.html, cart.html and checkout.html")
    findings = run_all(flow, ua)
    co = flow["checkout"]
    return {"site": meta["site"], "listed_price": flow["product"].headline_price, "checkout_total": co.total,
            "markup_pct": round(100 * (co.total / flow["product"].headline_price - 1), 1) if co.total and flow["product"].headline_price else None,
            "findings": [asdict(f) for f in findings],
            "patterns_found": sorted({f.pattern for f in findings})}


def html_report(result: dict) -> str:
    rows = "".join(f"<tr><td>{html.escape(CCPA_PATTERNS[f['pattern']])}</td><td>{f['severity']}</td>"
                   f"<td>{html.escape(f['detail'])}</td><td><code>{html.escape(f['evidence'])}</code></td></tr>" for f in result["findings"])
    clean = [CCPA_PATTERNS[p] for p in AUTOMATED if p not in result["patterns_found"]]
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>FeeWatch audit: {html.escape(result['site'])}</title>
<style>body{{font-family:system-ui;max-width:860px;margin:32px auto;color:#191919}}table{{border-collapse:collapse;width:100%}}
td,th{{border-bottom:1px solid #e3e3e3;padding:6px;text-align:left;vertical-align:top}}.k{{font-size:28px;font-weight:700}}</style></head><body>
<h1>Checkout transparency audit: {html.escape(result['site'])}</h1>
<p>Listed price <span class="k">₹{result['listed_price'] or 0:,.0f}</span> → amount to pay <span class="k">₹{result['checkout_total'] or 0:,.0f}</span>
({result['markup_pct'] if result['markup_pct'] is not None else 'n/a'}% more)</p>
<h2>Findings ({len(result['findings'])})</h2><table><tr><th>CCPA pattern</th><th>Severity</th><th>What we saw</th><th>Evidence</th></tr>{rows}</table>
<h2>Checked and not found</h2><p>{html.escape(', '.join(clean)) or 'none'}</p>
<p style="color:#666;font-size:13px">Automated screening against the CCPA Guidelines for Prevention and Regulation of Dark Patterns, 2023.
Findings are indicators for review, not a legal finding. Patterns not listed above need a manual review.</p></body></html>"""


def benchmark(results: list[dict], out_csv: Path) -> dict:
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["site", "listed_price", "checkout_total", "markup_pct", "findings", "patterns"])
        for r in results:
            w.writerow([r["site"], r["listed_price"], r["checkout_total"], r["markup_pct"], len(r["findings"]), "|".join(r["patterns_found"])])
    c = Counter(p for r in results for p in r["patterns_found"])
    return {"sites": len(results), "sites_with_any_finding": sum(1 for r in results if r["findings"]),
            "pattern_prevalence": {CCPA_PATTERNS[k]: v for k, v in c.most_common()}}
