// S4-01c rating trend chart logic tests. Run with `npm test` in dashboard/ or
// through tests/test_S4_01c.py. Each test names the criterion it covers.

import assert from "node:assert/strict";
import { test } from "node:test";

import { niceMax } from "../src/lib/chart.js";
import { STAR_TICKS, averagePosition, chartWeeks, countHeight, trendSummary, weekLabel } from "../src/lib/trendChart.js";

// Criterion 1 ------------------------------------------------------------

test("AC1 niceMax uses the finer steps", () => {
  assert.equal(niceMax(364), 400);
  assert.equal(niceMax(30), 30);
  assert.equal(niceMax(2), 2);
  assert.equal(niceMax(7), 8);
  assert.equal(niceMax(13), 15);
  assert.equal(niceMax(0), 1);
  assert.equal(niceMax(null), 1);
});

// Criterion 2 ------------------------------------------------------------

test("AC2 averagePosition maps the 1-5 scale to 0-100 percent", () => {
  assert.equal(averagePosition(1), 0);
  assert.equal(averagePosition(5), 100);
  assert.equal(averagePosition(2.5), 37.5);
  assert.equal(averagePosition(4.25), 81.25);
  assert.deepEqual(STAR_TICKS.map(averagePosition), [0, 25, 50, 75, 100]);
});

test("AC2 averagePosition is null without ratings and clamps outside 1-5", () => {
  for (const value of [null, undefined, NaN]) assert.equal(averagePosition(value), null);
  assert.equal(averagePosition(0), 0);
  assert.equal(averagePosition(6), 100);
});

test("AC2 countHeight is a 0-100 percent of the count scale", () => {
  assert.equal(countHeight(2, 2), 100);
  assert.equal(countHeight(1, 2), 50);
  assert.equal(countHeight(0, 2), 0);
  assert.equal(countHeight(null, 2), 0);
});

// Criterion 3 ------------------------------------------------------------

const PERIODS = [
  { period_start: "2026-11-26T00:00:00+00:00", rating_count: 2, average_rating: 4.5 },
  { period_start: "2026-09-10T00:00:00+00:00", rating_count: 0, average_rating: null },
  { period_start: "2026-10-08T00:00:00+00:00", rating_count: 1, average_rating: 4 },
];

test("AC3 weeks run oldest first, with no average for an empty week", () => {
  assert.deepEqual(chartWeeks(PERIODS), [
    { week: "2026-09-10", label: "10 Sep", count: 0, average: null, averageText: "—" },
    { week: "2026-10-08", label: "8 Oct", count: 1, average: 4, averageText: "4.0" },
    { week: "2026-11-26", label: "26 Nov", count: 2, average: 4.5, averageText: "4.5" },
  ]);
});

test("AC3 week labels are '10 Sep' in UTC", () => {
  assert.equal(weekLabel("2026-09-10T00:00:00+00:00"), "10 Sep");
  assert.equal(weekLabel("2026-12-31"), "31 Dec");
  assert.equal(weekLabel("2027-01-01T23:59:00Z"), "1 Jan");
});

// Criterion 4 ------------------------------------------------------------

test("AC4 each week's accessible name gives the week, ratings and average", () => {
  const [empty, one, two] = chartWeeks(PERIODS);
  assert.equal(trendSummary(empty), "Week of 10 Sep: no ratings");
  assert.equal(trendSummary(one), "Week of 8 Oct: 1 rating, average 4.0");
  assert.equal(trendSummary(two), "Week of 26 Nov: 2 ratings, average 4.5");
});
