// Scale and label helpers for the overview charts (S3-03c). Plain functions,
// so they are tested without a browser.

import { formatChange, formatCount, formatRate } from "./format.js";

// Colors from the validated reference palette (dataviz skill): the bar blue
// passes every categorical check on the white panel; the two dumbbell shades
// pass as an ordinal ramp (light end 2.11:1 on white).
export const COLORS = {
  bar: "#2a78d6",
  previous: "#86b6ef",
  current: "#256abf",
  grid: "#e1e0d9",
  baseline: "#c3c2b7",
};

export const FIELDS = [
  { field: "views", label: "Views" },
  { field: "addtocarts", label: "Add-to-carts" },
  { field: "purchases", label: "Purchases" },
  { field: "view_to_cart_rate", label: "View → cart" },
  { field: "cart_to_purchase_rate", label: "Cart → purchase" },
];

const RATE_FIELDS = new Set(["view_to_cart_rate", "cart_to_purchase_rate"]);

export function isRate(field) {
  return RATE_FIELDS.has(field);
}

// A clean scale maximum at least the value: 1, 1.5, 2, 2.5, 3, 4, 5, 6 or 8
// times a power of ten (S4-01c added the finer steps so the longest mark
// fills most of the chart). 1 when the value is missing or not positive.
export const SCALE_STEPS = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
export function niceMax(value) {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) return 1;
  const power = 10 ** Math.floor(Math.log10(value));
  for (const step of SCALE_STEPS) {
    const candidate = Number((step * power).toPrecision(12));
    if (candidate >= value) return candidate;
  }
  return Number((10 * power).toPrecision(12));
}

// Bar width as a percent of the scale, 0-100. 0 for a missing value or max.
export function barWidth(value, max) {
  if (typeof value !== "number" || !Number.isFinite(value) || !(max > 0)) return 0;
  return Math.min(100, Math.max(0, (value / max) * 100));
}

export function valueLabel(field, value) {
  return isRate(field) ? formatRate(value) : formatCount(value);
}

// Tooltip rows for a product: every funnel number, value first.
export function tooltipRows(product) {
  return FIELDS.map(({ field, label }) => ({ label, value: valueLabel(field, product[field]) }));
}

// label: the product's name and number, e.g. "Compact Mixing Bowl (item 461686)" (S3-03f).
export function rowSummary(product, label = `Item ${product.itemid}`) {
  return `${label}: ` + tooltipRows(product).map((r) => `${r.label} ${r.value}`).join(", ");
}

// Ticks for a dumbbell axis: 0, half and the maximum.
export function axisTicks(max) {
  return [0, max / 2, max];
}

export function moverRows(movers) {
  return movers.map((p) => ({
    itemid: p.itemid,
    previous: p.previous,
    current: p.current,
    change: formatChange(p.change, p.pct_change),
  }));
}
