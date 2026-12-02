"""Task tests for S4-02b: recommendation impressions, clicks and click-through
rate on the owner dashboard.

The panel's logic is tested with Node's built-in test runner
(dashboard/tests/recsPerformance.test.js, criteria 1-3 and 5); this file runs
those tests so CI covers them, and checks the panel itself.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "dashboard"
PANEL = DASHBOARD / "src" / "components" / "RecsPerformancePanel.jsx"
LIB = DASHBOARD / "src" / "lib" / "recsPerformance.js"
APP = DASHBOARD / "src" / "App.jsx"


def read(path):
    return path.read_text(encoding="utf-8")


# Criteria 1, 2, 3 and 5 (logic) ---------------------------------------------

def test_S4_02b_logic_tests_pass():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "--test", "tests/recsPerformance.test.js"],
        cwd=DASHBOARD, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    # Node prints "# pass 9" (TAP) or "ℹ pass 9" (spec), depending on version.
    assert re.search(r"\bfail 0\b", result.stdout), result.stdout
    assert re.search(r"\bpass ([1-9]\d*)", result.stdout), result.stdout


# Criterion 4 ----------------------------------------------------------------

def test_S4_02b_panel_shows_note_toggle_tiles_and_table():
    panel = read(PANEL)
    assert "Recommendation performance" in panel
    assert "{OBSERVED_NOTE}" in panel
    assert '<SegmentedControl label="Period" options={PERIOD_OPTIONS}' in panel
    assert "PERIODS.map" in panel and "PERIOD_LABELS[p]" in panel
    assert "summaryTiles(data)" in panel
    for header in ("Product", "Shown", "Clicked", "Click-through rate"):
        assert f">{header}</th>" in panel
    assert "<ProductName itemid={p.itemid} />" in panel


def test_S4_02b_panel_has_loading_error_and_empty_states():
    panel = read(PANEL)
    assert "<Loading />" in panel
    assert "<LoadError error={error} onRetry={retry} />" in panel
    assert "<Empty>{EMPTY_RECS}</Empty>" in panel
    assert "!hasActivity(data)" in panel


# Criterion 5 ----------------------------------------------------------------

def test_S4_02b_no_sales_claims_price_or_brand():
    for path in (PANEL, LIB):
        text = read(path).lower()
        for word in ("boost", "uplift", "revenue", "increase", "more sales", "price", "brand"):
            assert word not in text, f"{path.name} mentions {word}"
    assert "led to extra sales" in read(LIB)  # the note says what the numbers don't show


# Criterion 6 ----------------------------------------------------------------

def test_S4_02b_panel_reaches_motive_only_through_use_analytics():
    panel, lib = read(PANEL), read(LIB)
    assert 'import useAnalytics from "./useAnalytics.js"' in panel
    assert "useAnalytics(recsPerformanceUrl(" in panel
    for text in (panel, lib):
        assert "fetch" not in text and "XMLHttpRequest" not in text and "sendBeacon" not in text
    assert 'RECS_PERFORMANCE_PATH = "/analytics/recommendations/performance"' in lib


def test_S4_02b_route_exists_in_the_api():
    import api.main as api_main

    paths = api_main.app.openapi()["paths"]
    assert "get" in paths["/analytics/recommendations/performance"]


# Criterion 7 ----------------------------------------------------------------

def test_S4_02b_overview_renders_the_panel():
    app = read(APP)
    assert re.search(r'^import RecsPerformancePanel from "\./components/RecsPerformancePanel\.jsx";', app, re.M)
    assert "<RecsPerformancePanel storeKey={session.key} />" in app


def test_S4_02b_dashboard_builds(tmp_path):
    npm = shutil.which("npm")
    if npm is None:
        pytest.skip("npm is not installed")
    work = tmp_path / "dashboard"
    shutil.copytree(DASHBOARD, work, ignore=shutil.ignore_patterns("node_modules", "dist"))
    for args in (["ci", "--no-audit", "--no-fund"], ["run", "build"]):
        result = subprocess.run([npm, *args], cwd=work, capture_output=True, text=True, timeout=600)
        assert result.returncode == 0, result.stdout + result.stderr
    built = "".join(p.read_text(encoding="utf-8") for p in (work / "dist").rglob("*.js"))
    assert "Recommendation performance" in built
