// Helpers for the product page's rating trend chart (S4-01c): weekly average
// rating on a fixed 1-5 scale, and ratings per week on a count scale.

import { barWidth } from "./chart.js";
import { formatAverage } from "./productApi.js";

const MIN_STARS = 1;
const MAX_STARS = 5;
export const STAR_TICKS = [1, 2, 3, 4, 5];

// Fixed month names: Intl output differs between runtimes ("Sep" or "Sept").
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Position on the 1-5 scale as 0-100 percent from the bottom; null without ratings.
export function averagePosition(average) {
  if (typeof average !== "number" || !Number.isFinite(average)) return null;
  const clamped = Math.min(MAX_STARS, Math.max(MIN_STARS, average));
  return ((clamped - MIN_STARS) / (MAX_STARS - MIN_STARS)) * 100;
}

export function countHeight(count, max) {
  return barWidth(count, max);
}

export function weekLabel(isoDate) {
  const date = new Date(String(isoDate).slice(0, 10) + "T00:00:00Z");
  if (Number.isNaN(date.getTime())) return String(isoDate);
  return `${date.getUTCDate()} ${MONTHS[date.getUTCMonth()]}`;
}

// One entry per week, oldest first.
export function chartWeeks(periods) {
  return [...periods]
    .sort((a, b) => String(a.period_start).localeCompare(String(b.period_start)))
    .map((p) => {
      const count = p.rating_count ?? 0;
      const average = count > 0 && typeof p.average_rating === "number" ? p.average_rating : null;
      return {
        week: String(p.period_start).slice(0, 10),
        label: weekLabel(p.period_start),
        count,
        average,
        averageText: formatAverage(average),
      };
    });
}

export function trendSummary(week) {
  if (!week.count) return `Week of ${week.label}: no ratings`;
  const ratings = week.count === 1 ? "1 rating" : `${week.count} ratings`;
  return `Week of ${week.label}: ${ratings}, average ${week.averageText}`;
}
