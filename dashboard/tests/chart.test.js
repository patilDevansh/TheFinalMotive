// S3-03c chart logic tests. Run with `npm test` in dashboard/ or through
// tests/test_S3_03c.py. Each test names the acceptance criterion it covers.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  COLORS,
  FIELDS,
  axisTicks,
  barWidth,
  isRate,
  moverRows,
  niceMax,
  rowSummary,
  tooltipRows,
  valueLabel,
} from "../src/lib/chart.js";

// Criterion 2 ------------------------------------------------------------

test("AC2 niceMax is a clean step times a power of ten, at least the value", () => {
  // Steps 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8 (S4-01c).
  const cases = [
    [364, 400],
    [400, 400],
    [401, 500],
    [30, 30],
    [25, 25],
    [26, 30],
    [11, 15],
    [1, 1],
    [0.019, 0.02],
    [0.124, 0.15],
    [0.62, 0.8],
    [1_234_567, 1_500_000],
  ];
  for (const [value, expected] of cases) {
    assert.equal(niceMax(value), expected, `niceMax(${value})`);
    assert.ok(niceMax(value) >= value);
  }
});

test("AC2 niceMax is 1 for a zero, negative or missing value", () => {
  for (const value of [0, -5, null, undefined, NaN, Infinity]) assert.equal(niceMax(value), 1, String(value));
});

test("AC2 barWidth is a 0-100 percent of the scale", () => {
  assert.equal(barWidth(250, 500), 50);
  assert.equal(barWidth(500, 500), 100);
  assert.equal(barWidth(0, 500), 0);
  assert.equal(barWidth(0.0095, 0.02), 47.5);
  assert.equal(barWidth(900, 500), 100);
  assert.equal(barWidth(-3, 500), 0);
});

test("AC2 barWidth is 0 for a missing value or a zero maximum", () => {
  for (const value of [null, undefined, NaN, "12"]) assert.equal(barWidth(value, 500), 0, String(value));
  assert.equal(barWidth(10, 0), 0);
  assert.equal(barWidth(10, null), 0);
});

// Criterion 3 ------------------------------------------------------------

test("AC3 values print as counts or one-decimal percents, with a dash when missing", () => {
  assert.equal(valueLabel("views", 1234), "1,234");
  assert.equal(valueLabel("purchases", 0), "0");
  assert.equal(valueLabel("view_to_cart_rate", 0.1243), "12.4%");
  assert.equal(valueLabel("cart_to_purchase_rate", null), "—");
  assert.equal(isRate("views"), false);
  assert.equal(isRate("view_to_cart_rate"), true);
});

test("AC3 the fields match the table's five columns, in order", () => {
  assert.deepEqual(FIELDS.map((f) => f.field), [
    "views",
    "addtocarts",
    "purchases",
    "view_to_cart_rate",
    "cart_to_purchase_rate",
  ]);
});

// Criterion 4 ------------------------------------------------------------

const PRODUCT = {
  itemid: 336034,
  views: 285,
  addtocarts: 29,
  purchases: 15,
  view_to_cart_rate: 29 / 285,
  cart_to_purchase_rate: 15 / 29,
};

test("AC4 the tooltip lists all five funnel numbers, values first", () => {
  assert.deepEqual(tooltipRows(PRODUCT), [
    { label: "Views", value: "285" },
    { label: "Add-to-carts", value: "29" },
    { label: "Purchases", value: "15" },
    { label: "View → cart", value: "10.2%" },
    { label: "Cart → purchase", value: "51.7%" },
  ]);
  for (const row of tooltipRows(PRODUCT)) assert.deepEqual(Object.keys(row), ["label", "value"]);
});

test("AC4 the row's accessible name carries every value", () => {
  assert.equal(
    rowSummary(PRODUCT),
    "Item 336034: Views 285, Add-to-carts 29, Purchases 15, View → cart 10.2%, Cart → purchase 51.7%",
  );
});

// Criterion 5 ------------------------------------------------------------

test("AC5 mover rows carry both weeks and the formatted change", () => {
  const rows = moverRows([
    { itemid: 62259, current: 30, previous: 17, change: 13, pct_change: 13 / 17, trend: "rising" },
    { itemid: 460262, current: 10, previous: 30, change: -20, pct_change: -20 / 30, trend: "falling" },
    { itemid: 5, current: 3, previous: 0, change: 3, pct_change: null, trend: "new" },
  ]);
  assert.deepEqual(rows, [
    { itemid: 62259, previous: 17, current: 30, change: "+13 (+76.5%)" },
    { itemid: 460262, previous: 30, current: 10, change: "−20 (−66.7%)" },
    { itemid: 5, previous: 0, current: 3, change: "+3 (new)" },
  ]);
});

test("AC5 the dumbbell axis has ticks at 0, half and the maximum on one shared scale", () => {
  assert.deepEqual(axisTicks(50), [0, 25, 50]);
  const max = niceMax(Math.max(17, 30, 30, 10));
  assert.equal(max, 30);
  assert.deepEqual([barWidth(15, max), barWidth(30, max)], [50, 100]);
});

// Criterion 6 ------------------------------------------------------------

test("AC6 colors are the validated reference palette values", () => {
  assert.deepEqual(COLORS, {
    bar: "#2a78d6",
    previous: "#86b6ef",
    current: "#256abf",
    grid: "#e1e0d9",
    baseline: "#c3c2b7",
  });
});
