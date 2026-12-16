from feewatch.audit import audit_folder, benchmark, html_report
from feewatch.extract import extract, money


def test_money_parsing():
    assert money("Platform fee ₹9") == 9 and money("Rs. 1,299.50") == 1299.5 and money("free") is None


def test_dark_shop_findings(dark_flow):
    r = audit_folder(dark_flow)
    found = set(r["patterns_found"])
    assert {"drip_pricing", "basket_sneaking", "subscription_trap", "confirm_shaming",
            "trick_question", "false_urgency", "nagging"} <= found
    drip = [f for f in r["findings"] if f["pattern"] == "drip_pricing"][0]
    assert drip["amount"] == 54  # platform 9 + handling 15 + small cart 30
    assert r["listed_price"] == 249 and r["checkout_total"] == 322 and r["markup_pct"] == 29.3


def test_clean_shop_has_no_findings(clean_flow):
    r = audit_folder(clean_flow)
    assert r["findings"] == [], r["findings"]


def test_reports(dark_flow, clean_flow, tmp_path):
    rs = [audit_folder(dark_flow), audit_folder(clean_flow)]
    page = html_report(rs[0])
    assert "Drip pricing" in page and "<script" not in page
    summary = benchmark(rs, tmp_path / "b.csv")
    assert summary["sites"] == 2 and summary["sites_with_any_finding"] == 1
    assert (tmp_path / "b.csv").read_text().count("\n") == 3


def test_html_is_escaped():
    f = extract('<div data-fw="line"><b>x</b> <script>alert(1)</script> Fee ₹5</div><div data-fw="line">To pay ₹5</div>', "checkout")
    assert f.total == 5
