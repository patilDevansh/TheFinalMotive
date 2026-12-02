// The store's headline numbers (S3-03e): stat tiles for the overview and the
// store averages the product page compares against.

import { formatCount } from "./format.js";
import { formatAverage } from "./productApi.js";

export const SUMMARY_PATH = "/analytics/store/summary";

// Sparkline colours: de-emphasis grey (3.67:1 on white) and the validated
// accent blue for the latest week.
export const SPARK_COLORS = { line: "#7d8697", latest: "#2a78d6" };

const isCount = (v) => typeof v === "number" && Number.isFinite(v);

export function isSummary(body) {
  return (
    Array.isArray(body?.weeks) &&
    isCount(body?.totals?.views) &&
    isCount(body?.ratings?.count)
  );
}

export const EMPTY_SUMMARY = "No shopper activity yet.";

const METRICS = [
  { key: "views", label: "Views" },
  { key: "addtocarts", label: "Add-to-carts" },
  { key: "purchases", label: "Purchases" },
];

// "▲ 12.5% vs previous 7 days", "▼ 3 vs previous 7 days" (previous week 0),
// or "No change". direction is "up", "down" or "flat".
export function deltaText(current, previous) {
  const change = current - previous;
  if (change === 0) return { text: "No change", direction: "flat", words: "no change" };
  const direction = change > 0 ? "up" : "down";
  const arrow = change > 0 ? "▲" : "▼";
  const amount = previous > 0 ? `${Math.abs((change / previous) * 100).toFixed(1)}%` : formatCount(Math.abs(change));
  const word = change > 0 ? "up" : "down";
  return {
    text: `${arrow} ${amount} vs previous 7 days`,
    direction,
    words: `${word} ${amount} on the previous 7 days`,
  };
}

export function kpiTiles(summary) {
  const weeks = summary.weeks;
  const last = weeks[weeks.length - 1] ?? {};
  const before = weeks[weeks.length - 2] ?? {};
  const tiles = METRICS.map(({ key, label }) => {
    const value = last[key] ?? 0;
    const previous = before[key] ?? 0;
    return {
      key,
      label: `${label}, last 7 days`,
      value: formatCount(value),
      raw: value,
      previous,
      delta: deltaText(value, previous),
      spark: weeks.map((w) => w[key] ?? 0),
      weekStarts: weeks.map((w) => w.start),
    };
  });
  const ratings = summary.ratings;
  tiles.push({
    key: "rating",
    label: "Average rating",
    value: formatAverage(ratings.average),
    note: `from ${formatCount(ratings.count)} ratings and ${formatCount(ratings.review_count)} reviews`,
  });
  return tiles;
}

// Polyline points for a sparkline in a width x height box: oldest at the
// left, highest value at the top, all zeros on the baseline.
export function sparkPoints(values, width, height, pad = 4) {
  if (!values.length) return [];
  const max = Math.max(...values);
  const span = values.length > 1 ? (width - 2 * pad) / (values.length - 1) : 0;
  return values.map((v, i) => {
    const x = pad + i * span;
    const y = max > 0 ? height - pad - (v / max) * (height - 2 * pad) : height - pad;
    return [Number(x.toFixed(2)), Number(y.toFixed(2))];
  });
}

export function tileSummary(tile) {
  if (tile.key === "rating") return `${tile.label}: ${tile.value}, ${tile.note}.`;
  const weekly = tile.spark.map((v) => formatCount(v)).join(", ");
  return `${tile.label}: ${tile.value}, ${tile.delta.words}. Weekly for the last ${tile.spark.length} weeks, oldest first: ${weekly}.`;
}
