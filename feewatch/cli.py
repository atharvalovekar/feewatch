"""feewatch crawl sites/demo_dark.json --out runs/demo_dark
feewatch audit runs/demo_dark [runs/other ...] --report-dir reports"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .audit import audit_folder, benchmark, html_report


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="feewatch")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("crawl"); c.add_argument("site"); c.add_argument("--out", required=True); c.add_argument("--pause", type=float, default=3.0)
    a = sub.add_parser("audit"); a.add_argument("folders", nargs="+"); a.add_argument("--report-dir", default="reports")
    args = ap.parse_args(argv)
    if args.cmd == "crawl":
        from .crawler import crawl
        site = json.loads(Path(args.site).read_text())
        if site["start_url"].startswith("demo:"):
            site["start_url"] = (Path(args.site).resolve().parents[1] / "demo_shop" / site["start_url"][5:]).as_uri() + "/"
        print(json.dumps(asyncio.run(crawl(site, Path(args.out), args.pause)), indent=2))
    else:
        rd = Path(args.report_dir); rd.mkdir(parents=True, exist_ok=True)
        results = []
        for f in args.folders:
            r = audit_folder(Path(f)); results.append(r)
            (rd / f"{r['site']}.html").write_text(html_report(r), encoding="utf-8")
            (rd / f"{r['site']}.json").write_text(json.dumps(r, indent=2))
        print(json.dumps(benchmark(results, rd / "benchmark.csv"), indent=2))


if __name__ == "__main__":
    main()
