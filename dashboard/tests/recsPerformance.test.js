// S4-02b logic tests. Run with `node --test tests/recsPerformance.test.js` in
// dashboard/, or through tests/test_S4_02b.py. Each test names its criterion.

import assert from "node:assert/strict";
import { test } from "node:test";

import { MISSING } from "../src/lib/format.js";
import {
  EMPTY_RECS,
  OBSERVED_NOTE,
  PERIODS,
  PERIOD_LABELS,
  RECS_PERFORMANCE_PATH,
  hasActivity,
  periodStart,
  recsPerformanceUrl,
  summaryTiles,
} from "../src/lib/recsPerformance.js";

const TODAY = new Date("2026-12-05T15:30:00Z");

function params(url) {
  return Object.fromEntries(new URL(url, "http://x").searchParams);
}

// Criterion 1 ------------------------------------------------------------

test("S4-02b AC1 url for all time has only n", () => {
  const url = recsPerformanceUrl({ today: TODAY });
  assert.ok(url.startsWith(`${RECS_PERFORMANCE_PATH}?`));
  assert.deepEqual(params(url), { n: "10" });
});

test("S4-02b AC1 url for 30 and 7 days has the UTC start date", () => {
  assert.deepEqual(params(recsPerformanceUrl({ period: "30", n: 25, today: TODAY })), {
    n: "25",
    start: "2026-11-06",
  });
  assert.deepEqual(params(recsPerformanceUrl({ period: "7", today: TODAY })), {
    n: "10",
    start: "2026-11-29",
  });
});

test("S4-02b AC1 url throws on an unknown period or a bad n", () => {
  assert.throws(() => recsPerformanceUrl({ period: "90", today: TODAY }));
  for (const n of [0, 101, 2.5, "10"]) assert.throws(() => recsPerformanceUrl({ n, today: TODAY }));
  assert.doesNotThrow(() => recsPerformanceUrl({ n: 100, today: TODAY }));
});

// Criterion 2 ------------------------------------------------------------

test("S4-02b AC2 periodStart for each period", () => {
  assert.equal(periodStart("all", TODAY), null);
  assert.equal(periodStart("7", TODAY), "2026-11-29");
  assert.equal(periodStart("30", TODAY), "2026-11-06");
  // Across a month and year boundary.
  assert.equal(periodStart("7", new Date("2027-01-03T01:00:00Z")), "2026-12-28");
  assert.throws(() => periodStart("14", TODAY));
});

test("S4-02b AC2 every period has a label", () => {
  assert.deepEqual(PERIODS, ["all", "30", "7"]);
  assert.deepEqual(
    PERIODS.map((p) => PERIOD_LABELS[p]),
    ["All time", "Last 30 days", "Last 7 days"],
  );
});

// Criterion 3 ------------------------------------------------------------

test("S4-02b AC3 summaryTiles formats totals and rates", () => {
  assert.deepEqual(summaryTiles({ impressions: 1200, clicks: 36, click_through_rate: 0.03 }), [
    { label: "Shown", value: "1,200" },
    { label: "Clicked", value: "36" },
    { label: "Click-through rate", value: "3.0%" },
  ]);
});

test("S4-02b AC3 a missing click-through rate shows as missing, never 0", () => {
  const tiles = summaryTiles({ impressions: 0, clicks: 2, click_through_rate: null });
  assert.equal(tiles[2].value, MISSING);
  assert.notEqual(tiles[2].value, "0.0%");
});

test("S4-02b AC3 hasActivity", () => {
  assert.equal(hasActivity({ impressions: 0, clicks: 0, products: [] }), false);
  assert.equal(hasActivity(null), false);
  assert.equal(hasActivity({ impressions: 3, clicks: 0, products: [] }), true);
  assert.equal(hasActivity({ impressions: 0, clicks: 1, products: [] }), true);
});

// Criterion 5 ------------------------------------------------------------

test("S4-02b AC5 the wording is observed performance with no sales promise", () => {
  assert.match(OBSERVED_NOTE, /^Observed numbers:/);
  assert.match(OBSERVED_NOTE, /don't show whether recommendations led to extra sales/);
  for (const text of [OBSERVED_NOTE, EMPTY_RECS]) {
    assert.doesNotMatch(text.toLowerCase(), /boost|uplift|revenue|increase|more sales/);
  }
});
