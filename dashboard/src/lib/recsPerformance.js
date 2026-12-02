// Recommendation performance on the dashboard (S4-02b). Builds the request
// for GET /analytics/recommendations/performance (api/recs_performance.py)
// and shapes its numbers. These are observed impressions and clicks only.

import { formatCount, formatRate } from "./format.js";

export const RECS_PERFORMANCE_PATH = "/analytics/recommendations/performance";

export const PERIODS = ["all", "30", "7"];
export const PERIOD_LABELS = { all: "All time", 30: "Last 30 days", 7: "Last 7 days" };

export const OBSERVED_NOTE =
  "Observed numbers: how often shoppers were shown Motive's recommendations and clicked them. " +
  "They don't show whether recommendations led to extra sales.";

export const EMPTY_RECS = "No recommendations have been shown in this period yet.";

// The first UTC day of a period that includes today; null for all time.
export function periodStart(period, today = new Date()) {
  if (!PERIODS.includes(period)) throw new Error(`Unknown period: ${period}`);
  if (period === "all") return null;
  const start = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate()));
  start.setUTCDate(start.getUTCDate() - (Number(period) - 1));
  return start.toISOString().slice(0, 10);
}

export function recsPerformanceUrl({ period = "all", n = 10, today = new Date() } = {}) {
  if (!Number.isInteger(n) || n < 1 || n > 100) throw new Error(`n must be 1 to 100: ${n}`);
  const query = new URLSearchParams({ n: String(n) });
  const start = periodStart(period, today);
  if (start) query.set("start", start);
  return `${RECS_PERFORMANCE_PATH}?${query.toString()}`;
}

export function summaryTiles(data) {
  return [
    { label: "Shown", value: formatCount(data?.impressions) },
    { label: "Clicked", value: formatCount(data?.clicks) },
    { label: "Click-through rate", value: formatRate(data?.click_through_rate) },
  ];
}

export function hasActivity(data) {
  return Boolean(data) && ((data.impressions ?? 0) > 0 || (data.clicks ?? 0) > 0);
}
