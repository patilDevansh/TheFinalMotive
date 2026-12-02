"""Task tests for S4-01c: the rating trend chart and finer chart scales.

The chart logic is tested with Node's built-in test runner
(dashboard/tests/trend-chart.test.js); this file runs it so CI covers it, and
checks how the chart is wired into the product page.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "dashboard"


def read(relative):
    return (DASHBOARD / relative).read_text()


def test_S4_01c_logic_tests_pass():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "--test", "tests/trend-chart.test.js", "tests/chart.test.js"],
        cwd=DASHBOARD, capture_output=True, text=True, timeout=120,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    for criterion in ("AC1", "AC2", "AC3", "AC4"):
        assert criterion in output, f"no {criterion} tests ran"
    assert re.search(r"fail 0", output), output


# Criterion 1 ----------------------------------------------------------------

def test_S4_01c_scale_steps():
    chart = read("src/lib/chart.js")
    assert "export const SCALE_STEPS = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];" in chart
    assert "for (const step of SCALE_STEPS)" in chart


# Criterion 3 ----------------------------------------------------------------

def chart_source():
    return read("src/components/RatingTrendChart.jsx")


def test_S4_01c_dots_on_a_fixed_scale_with_no_connecting_line():
    text = chart_source()
    assert "{w.average !== null && (" in text  # no dot for an empty week
    assert "bottom: `${averagePosition(w.average)}%`" in text
    assert "STAR_TICKS.map" in text
    assert "<polyline" not in text and "<path" not in text and "trend-line" not in text


def test_S4_01c_columns_with_counts_on_one_week_axis():
    text = chart_source()
    assert "{w.count > 0 && (" in text
    assert "height: `${countHeight(w.count, max)}%`" in text
    assert "{formatCount(w.count)}" in text
    assert 'className="trend-label">{w.label}</span>' in text
    assert "const max = niceMax(Math.max(0, ...weeks.map((w) => w.count)));" in text


def test_S4_01c_one_blue_and_text_in_text_ink():
    text = chart_source()
    assert text.count("background: COLORS.bar") == 2
    assert "color:" not in text
    css = read("src/styles.css")
    block = css[css.index("/* Rating trend chart (S4-01c)"):css.rindex("@media (max-width: 640px)")]
    for color in re.findall(r"(?<![-\w])color:\s*([^;]+);", block):
        assert color.strip() in {"var(--ink)", "var(--muted)"}, color


# Criterion 4 ----------------------------------------------------------------

def test_S4_01c_weeks_are_hover_and_focus_targets():
    text = chart_source()
    assert "tabIndex={0}" in text and 'role="img"' in text
    assert "aria-label={trendSummary(w)}" in text
    assert "onPointerMove={(event) => show(index, event)}" in text
    assert "onFocus={() => show(index, null)}" in text
    assert "<ChartTooltip" in text


# Criterion 5 ----------------------------------------------------------------

def test_S4_01c_trend_section_defaults_to_the_chart_and_keeps_its_states():
    page = read("src/components/ProductPage.jsx")
    section = page[page.index("function TrendSection("):page.index("export default function ProductPage(")]
    assert 'const [view, setView] = useState("chart");' in section
    assert "<ViewToggle view={view} onChange={setView} />" in section
    assert re.search(r'view === "chart" && \(\s*<RatingTrendChart periods=\{data.periods\} />', section)
    assert re.search(r'view === "table" && \(\s*<table className="compact">', section)
    assert "useAnalytics(ratingTrendUrl(itemid), storeKey, isTrend)" in section
    assert "<Loading />" in section and "<Empty>{EMPTY.trend}</Empty>" in section
    assert "<SectionError error={error} onRetry={retry} onNotFound={onNotFound} />" in section
