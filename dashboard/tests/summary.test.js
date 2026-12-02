// S3-03e stat tile logic tests. Run with `npm test` in dashboard/ or through
// tests/test_S3_03e.py. Each test names the acceptance criterion it covers.

import assert from "node:assert/strict";
import { test } from "node:test";

import { SPARK_COLORS, SUMMARY_PATH, deltaText, isSummary, kpiTiles, sparkPoints, tileSummary } from "../src/lib/summary.js";

const SUMMARY = {
  as_of: "2026-11-30T00:00:00Z",
  weeks: [
    { start: "2026-11-09", views: 1521, addtocarts: 174, purchases: 77 },
    { start: "2026-11-16", views: 1400, addtocarts: 120, purchases: 54 },
    { start: "2026-11-23", views: 1575, addtocarts: 120, purchases: 50 },
  ],
  totals: { views: 4496, addtocarts: 414, purchases: 181, view_to_cart_rate: 0.092, cart_to_purchase_rate: 0.437 },
  ratings: { average: 4.0822, count: 596, review_count: 272 },
};

// Criterion 3 ------------------------------------------------------------

test("AC3 the summary request and body check", () => {
  assert.equal(SUMMARY_PATH, "/analytics/store/summary");
  assert.equal(isSummary(SUMMARY), true);
  assert.equal(isSummary({ weeks: [] }), false);
  assert.equal(isSummary({ weeks: [], totals: { views: 0 }, ratings: { count: 0 } }), true);
});

test("AC3 deltaText: percent, absolute when the previous week was 0, and no change", () => {
  assert.deepEqual(deltaText(1575, 1400), { text: "▲ 12.5% vs previous 7 days", direction: "up", words: "up 12.5% on the previous 7 days" });
  assert.deepEqual(deltaText(50, 54), { text: "▼ 7.4% vs previous 7 days", direction: "down", words: "down 7.4% on the previous 7 days" });
  assert.equal(deltaText(0, 3).text, "▼ 100.0% vs previous 7 days");
  assert.equal(deltaText(3, 0).text, "▲ 3 vs previous 7 days");
  assert.deepEqual(deltaText(120, 120), { text: "No change", direction: "flat", words: "no change" });
});

test("AC3 kpiTiles: three weekly metrics and the average rating", () => {
  const tiles = kpiTiles(SUMMARY);
  assert.deepEqual(tiles.map((t) => t.label), [
    "Views, last 7 days",
    "Add-to-carts, last 7 days",
    "Purchases, last 7 days",
    "Average rating",
  ]);
  const [views, carts, purchases, rating] = tiles;
  assert.equal(views.value, "1,575");
  assert.equal(views.previous, 1400);
  assert.deepEqual(views.spark, [1521, 1400, 1575]);
  assert.equal(views.delta.direction, "up");
  assert.equal(carts.delta.text, "No change");
  assert.equal(purchases.delta.direction, "down");
  assert.equal(rating.value, "4.1");
  assert.equal(rating.note, "from 596 ratings and 272 reviews");
});

// Criterion 4 ------------------------------------------------------------

test("AC4 sparkPoints: oldest left, highest top, zeros on the baseline", () => {
  const points = sparkPoints([0, 5, 10], 120, 32);
  assert.deepEqual(points, [[4, 28], [60, 16], [116, 4]]);
  assert.deepEqual(sparkPoints([0, 0, 0], 120, 32).map(([, y]) => y), [28, 28, 28]);
  assert.deepEqual(sparkPoints([], 120, 32), []);
  assert.deepEqual(sparkPoints([7], 120, 32), [[4, 4]]);
});

test("AC4 each tile's accessible name gives value, change and weekly values", () => {
  const [views, , , rating] = kpiTiles(SUMMARY);
  assert.equal(
    tileSummary(views),
    "Views, last 7 days: 1,575, up 12.5% on the previous 7 days. Weekly for the last 3 weeks, oldest first: 1,521, 1,400, 1,575.",
  );
  assert.equal(tileSummary(rating), "Average rating: 4.1, from 596 ratings and 272 reviews.");
});

test("AC4 sparkline colours: de-emphasis grey and the validated accent", () => {
  assert.deepEqual(SPARK_COLORS, { line: "#7d8697", latest: "#2a78d6" });
});
