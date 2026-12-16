import json
import shutil
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parents[1] / "demo_shop"


def make_flow(tmp_path: Path, variant: str) -> Path:
    d = tmp_path / f"demo_{variant}"
    d.mkdir()
    for s in ("product", "cart", "checkout"):
        shutil.copy(DEMO / variant / f"{s}.html", d / f"{s}.html")
    shutil.copy(DEMO / variant / "product.html", d / "product_reload.html")  # static page = timer restarts on reload
    (d / "meta.json").write_text(json.dumps({"site": f"demo_{variant}", "user_added": ["Party Snack Pack"]}))
    return d


@pytest.fixture
def dark_flow(tmp_path):
    return make_flow(tmp_path, "dark")


@pytest.fixture
def clean_flow(tmp_path):
    return make_flow(tmp_path, "clean")
