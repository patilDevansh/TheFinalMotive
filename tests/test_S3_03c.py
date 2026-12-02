"""Task tests for S3-03c: charts for the dashboard's two overview panels.

The chart logic is tested with Node's built-in test runner
(dashboard/tests/chart.test.js); this file runs those tests so CI covers them,
and checks how the charts are wired into the panels.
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


def test_S3_03c_logic_tests_pass():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "--test", "tests/chart.test.js"], cwd=DASHBOARD, capture_output=True, text=True, timeout=120
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    for criterion in ("AC2", "AC3", "AC4", "AC5", "AC6"):
        assert criterion in output, f"no {criterion} tests ran"
    assert re.search(r"fail 0", output), output


# Criterion 1 ----------------------------------------------------------------

def test_S3_03c_toggle_reports_its_state():
    # S3-03d moved the buttons into the shared SegmentedControl.
    toggle = read("src/components/ViewToggle.jsx")
    assert '["chart", "Chart"]' in toggle and '["table", "Table"]' in toggle
    assert "<SegmentedControl" in toggle
    assert "aria-pressed={value === optionValue}" in read("src/components/SegmentedControl.jsx")


@pytest.mark.parametrize("panel, chart", [("ProductTable.jsx", "ProductBars"), ("TrendsPanel.jsx", "MoversDumbbell")])
def test_S3_03c_panels_default_to_the_chart_and_keep_the_table(panel, chart):
    text = read(f"src/components/{panel}")
    assert 'const [view, setView] = useState("chart");' in text
    assert "<ViewToggle view={view} onChange={setView} />" in text
    assert re.search(rf'view === "chart" && \(\s*<{chart} ', text)
    assert re.search(r'view === "table" && \(\s*<table>', text)


# Criterion 3 ----------------------------------------------------------------

def test_S3_03c_bars_are_one_color_in_api_order_for_the_sorted_field():
    bars = read("src/components/ProductBars.jsx")
    assert "products.map((p, index) =>" in bars  # API order, never re-sorted
    assert ".sort(" not in bars
    assert "background: COLORS.bar" in bars
    assert "barWidth(p[sortBy], max)" in bars
    assert "valueLabel(sortBy, p[sortBy])" in bars
    assert "<ProductBars products={products} sortBy={sortBy} />" in read("src/components/ProductTable.jsx")


def test_S3_03c_bar_marks_are_thin_with_a_rounded_end_only():
    css = read("src/styles.css")
    bar = re.search(r"\.bar \{([^}]*)\}", css).group(1)
    assert "height: 18px" in bar and "max-height: 18px" in bar
    assert "border-radius: 0 4px 4px 0" in bar


# Criteria 4-5: hover and keyboard ---------------------------------------------

@pytest.mark.parametrize("component", ["ProductBars.jsx", "MoversDumbbell.jsx"])
def test_S3_03c_rows_are_hover_and_focus_targets(component):
    text = read(f"src/components/{component}")
    assert "tabIndex={0}" in text and 'role="img"' in text and "aria-label=" in text
    assert "onPointerMove={(event) => show(index, event)}" in text
    assert "onFocus={() => show(index, null)}" in text
    assert "<ChartTooltip" in text


def test_S3_03c_tooltip_renders_text_not_html():
    tooltip = read("src/components/ChartTooltip.jsx")
    assert "dangerouslySetInnerHTML" not in tooltip
    assert '<strong>{row.value}</strong> <span>{row.label}</span>' in tooltip
    assert 'role="tooltip"' in tooltip


def test_S3_03c_dumbbell_has_two_dots_a_line_a_legend_and_the_change():
    text = read("src/components/MoversDumbbell.jsx")
    assert text.count('className="dumbbell-dot"') == 2
    assert "background: COLORS.previous" in text and "background: COLORS.current" in text
    assert 'className="dumbbell-line"' in text
    assert "Previous week" in text and "This week" in text and 'className="chart-legend"' in text
    assert '<span className="dumbbell-change">{r.change}</span>' in text


# Criterion 6 ----------------------------------------------------------------

def test_S3_03c_text_never_wears_a_data_color():
    css = read("src/styles.css")
    charts = css[css.index("/* Charts (S3-03c)"):]
    for rule in re.findall(r"([^{}]+)\{([^}]*)\}", charts):
        selector, body = rule
        colors = re.findall(r"(?<![-\w])color:\s*([^;]+);", body)
        for color in colors:
            assert color.strip() in {"var(--ink)", "var(--muted)"}, f"{selector.strip()} uses {color}"
    for component in ("ProductBars.jsx", "MoversDumbbell.jsx"):
        assert "color: COLORS" not in read(f"src/components/{component}")


def test_S3_03c_no_chart_library():
    import json

    package = json.loads(read("package.json"))
    assert set(package["dependencies"]) == {"react", "react-dom"}
