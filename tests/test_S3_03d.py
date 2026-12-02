"""Task tests for S3-03d: the owner dashboard's redesign.

The redesign changes how the dashboard looks, not what it does, so these
tests check the design tokens and their contrast, the shared segmented
control, the layout and focus rules; the behaviour tests of S3-03, S3-03b,
S3-03c and S4-01 keep running unchanged in their own files.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "dashboard"
SRC = DASHBOARD / "src"


def read(relative):
    return (DASHBOARD / relative).read_text()


CSS = read("src/styles.css")

TOKENS = {
    "--canvas": "#eef1f5",
    "--surface": "#ffffff",
    "--ink": "#18212f",
    "--ink-2": "#4a5566",
    "--muted": "#677184",
    "--line": "#dfe3ea",
    "--accent": "#2a78d6",
    "--accent-strong": "#1c5cab",
}


def token(name):
    match = re.search(rf"{re.escape(name)}:\s*(#[0-9a-fA-F]{{6}})\s*;", CSS)
    assert match, f"{name} is not defined"
    return match.group(1).lower()


def luminance(hex_color):
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a, b):
    la, lb = sorted([luminance(a), luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


# Criterion 1 ----------------------------------------------------------------

def test_S3_03d_tokens_are_defined():
    for name, value in TOKENS.items():
        assert token(name) == value, name
    for size in ("0.8125rem", "0.875rem", "1rem", "1.25rem", "1.75rem"):
        assert size in CSS
    assert "--radius-panel: 14px;" in CSS and "--radius-control: 8px;" in CSS
    for step in (4, 8, 12, 16, 20, 24, 32):
        assert re.search(rf"--space-\d+: {step}px;", CSS), step


def test_S3_03d_component_styles_use_tokens_not_raw_colors():
    root_end = CSS.index("}", CSS.index(":root {"))
    body = CSS[root_end + 1:CSS.index("/* Charts (S3-03c)")]
    raw = re.findall(r"#[0-9a-fA-F]{3,6}\b", body)
    assert raw == [], f"raw colors outside the tokens: {raw}"


def test_S3_03d_panels_use_hairlines_not_drop_shadows():
    panel = re.search(r"\.panel \{([^}]*)\}", CSS).group(1)
    assert "border: 1px solid var(--line)" in panel
    assert "box-shadow" not in panel
    # Only the chart tooltip floats.
    shadows = [rule for rule in re.findall(r"([^{}]+)\{[^}]*box-shadow:\s*0 \d+px", CSS)]
    assert [s.strip() for s in shadows] == [".chart-tooltip"]


# Criterion 2 ----------------------------------------------------------------

def test_S3_03d_text_contrast():
    surface, canvas = token("--surface"), token("--canvas")
    assert contrast(token("--ink"), surface) >= 4.5
    assert contrast(token("--ink"), canvas) >= 4.5
    assert contrast(token("--ink-2"), surface) >= 4.5
    assert contrast(token("--ink-2"), canvas) >= 4.5
    assert contrast(token("--muted"), surface) >= 4.5
    # Selected segmented buttons: white label on the strong accent.
    assert contrast("#ffffff", token("--accent-strong")) >= 4.5


def test_S3_03d_selected_buttons_use_the_strong_accent():
    selected = re.search(r'\.segmented button\[aria-pressed="true"\] \{([^}]*)\}', CSS).group(1)
    assert "background: var(--accent-strong)" in selected
    assert "color: var(--surface)" in selected


def test_S3_03d_text_on_the_canvas_never_uses_muted():
    header = re.search(r"\.page-header p \{([^}]*)\}", CSS).group(1)
    assert "var(--ink-2)" in header
    assert "color: var(--ink-2)" in re.search(r"\.main > \.state \{([^}]*)\}", CSS).group(1)


# Criterion 3 ----------------------------------------------------------------

def test_S3_03d_every_toggle_is_the_shared_segmented_control():
    control = read("src/components/SegmentedControl.jsx")
    assert "aria-pressed={value === optionValue}" in control and 'role="group"' in control
    sources = {p.name: p.read_text() for p in SRC.rglob("*.jsx")}
    for name, text in sources.items():
        if name == "SegmentedControl.jsx":
            continue
        assert "aria-pressed" not in text, f"{name} builds its own toggle"
    assert "<SegmentedControl" in sources["ViewToggle.jsx"]
    assert 'label="Show" options={ORDER_OPTIONS}' in sources["ProductTable.jsx"]
    assert 'label="Direction" options={DIRECTION_OPTIONS}' in sources["TrendsPanel.jsx"]
    assert "<select value={order}" not in sources["ProductTable.jsx"]


# Criterion 4 ----------------------------------------------------------------

def test_S3_03d_app_bar_and_page_header():
    app = read("src/App.jsx")
    assert '<span className="store-chip">Store: {session.store}</span>' in app
    assert 'route.page === "overview" && <PageHeader asOf={asOf} />' in app
    assert "<TrendsPanel storeKey={session.key} onAsOf={setAsOf} />" in app
    header = read("src/components/PageHeader.jsx")
    assert "<h1>Store overview</h1>" in header
    assert "{freshness(asOf)}" in header
    assert "Shopper activity up to ${DATE.format(date)}." in read("src/lib/freshness.js")


def test_S3_03d_freshness_line():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    script = (
        "import { freshness } from './src/lib/freshness.js';"
        "console.log(JSON.stringify([freshness('2026-11-30T00:00:00Z'), freshness(null), freshness('nope')]));"
    )
    result = subprocess.run(
        [node, "--input-type=module", "-e", script], cwd=DASHBOARD, capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == (
        '["Shopper activity up to 30 Nov 2026.",'
        '"Views, add-to-carts and purchases from your store.",'
        '"Views, add-to-carts and purchases from your store."]'
    )


def test_S3_03d_panels_side_by_side_from_1180px_and_stacked_below():
    wide = re.search(r"@media \(min-width: 1180px\) \{(.*?)\n\}", CSS, re.S).group(1)
    assert "grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);" in wide
    assert ".main-overview > .page-header" in wide and "grid-column: 1 / -1;" in wide
    main = re.search(r"\.main \{([^}]*)\}", CSS).group(1)
    assert "grid-template-columns" not in main  # one column unless wide
    assert 'route.page === "overview" ? " main-overview" : ""' in read("src/App.jsx")


def test_S3_03d_phone_layout_rules():
    assert "@media (max-width: 640px)" in CSS
    phone = CSS[CSS.rindex("@media (max-width: 640px)"):]
    assert 'grid-template-areas: "label change" "track track";' in phone


# Criterion 5 ----------------------------------------------------------------

def test_S3_03d_keyboard_focus_is_visible_everywhere():
    focus = re.search(r":where\(a, button, input, select\):focus-visible \{([^}]*)\}", CSS).group(1)
    assert "outline: 2px solid var(--accent)" in focus
    assert "outline: none" not in CSS.replace(
        "cursor: default; outline: none;", ""
    )  # only chart rows drop the outline, and they draw their own ring
    assert ".bar-row:focus-visible, .dumbbell-row:focus-visible { box-shadow: inset 0 0 0 2px var(--accent); }" in CSS


def test_S3_03d_motion_respects_reduced_motion():
    transitions = [m.start() for m in re.finditer(r"transition:", CSS)]
    assert transitions, "expected hover transitions"
    block_start = CSS.index("@media (prefers-reduced-motion: no-preference)")
    block_end = CSS.index("\n}", block_start)
    for position in transitions:
        assert block_start < position < block_end, "a transition outside the reduced-motion guard"
    assert "animation" not in CSS


def test_S3_03d_copy_rules():
    for path in SRC.rglob("*.jsx"):
        text = path.read_text()
        assert "←" not in text and "→ " not in text.replace("View → cart", "").replace("Cart → purchase", ""), path.name
        assert " · " not in text, f"{path.name} joins text with a middle dot"
        assert "text-transform: uppercase" not in CSS


# Criterion 6 ----------------------------------------------------------------

def test_S3_03d_build_succeeds(tmp_path):
    npm = shutil.which("npm")
    if npm is None:
        pytest.skip("npm is not installed")
    work = tmp_path / "dashboard"
    shutil.copytree(DASHBOARD, work, ignore=shutil.ignore_patterns("node_modules", "dist"))
    for args in (["ci", "--no-audit", "--no-fund"], ["run", "build"], ["test"]):
        result = subprocess.run([npm, *args], cwd=work, capture_output=True, text=True, timeout=600)
        assert result.returncode == 0, result.stdout + result.stderr
