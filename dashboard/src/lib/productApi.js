// Requests and display helpers for one product's page (S4-01). Every
// endpoint is a GET route already on main; the store key is added by getJson.

const DAY_MS = 24 * 60 * 60 * 1000;
export const TREND_WEEKS = 12;

function productPath(itemid, suffix) {
  return `/analytics/products/${encodeURIComponent(itemid)}/${suffix}`;
}

export function funnelUrl(itemid) {
  return productPath(itemid, "funnel");
}

export function ratingsUrl(itemid) {
  return productPath(itemid, "ratings");
}

function isoDay(date) {
  return date.toISOString().slice(0, 10);
}

// The last 12 weeks, today included: end is the day after today (the API's
// end is exclusive) and start is 12 weeks before end.
export function trendRange(today = new Date()) {
  const todayUtc = Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate());
  const end = new Date(todayUtc + DAY_MS);
  const start = new Date(end.getTime() - TREND_WEEKS * 7 * DAY_MS);
  return { start: isoDay(start), end: isoDay(end) };
}

export function ratingTrendUrl(itemid, today = new Date()) {
  const { start, end } = trendRange(today);
  const query = new URLSearchParams({ start, end, period_days: "7" });
  return `${productPath(itemid, "rating-trend")}?${query}`;
}

const isCount = (v) => typeof v === "number" && Number.isFinite(v);

export function isFunnel(body) {
  return isCount(body?.views) && isCount(body?.addtocarts) && isCount(body?.purchases);
}

export function isRatings(body) {
  return isCount(body?.rating_count);
}

export function isTrend(body) {
  return Array.isArray(body?.periods);
}

export function notFoundMessage(itemid) {
  return `We couldn't find product ${itemid} in your store.`;
}

export const EMPTY = {
  funnel: "No shopper activity for this product yet.",
  ratings: "No ratings yet.",
  trend: `No ratings in the last ${TREND_WEEKS} weeks.`,
};

// Funnel steps with bar widths as shares of views (0 when there are none).
export function funnelSteps(funnel) {
  const views = funnel.views;
  const share = (n) => (views > 0 ? Math.min(n / views, 1) : 0);
  return [
    { key: "views", label: "Views", count: funnel.views, share: share(funnel.views) },
    { key: "addtocarts", label: "Add-to-carts", count: funnel.addtocarts, share: share(funnel.addtocarts) },
    { key: "purchases", label: "Purchases", count: funnel.purchases, share: share(funnel.purchases) },
  ];
}

export function formatAverage(value) {
  return value === null || value === undefined || Number.isNaN(value) ? "—" : value.toFixed(1);
}

// One row per week, oldest first.
export function trendRows(periods) {
  return [...periods]
    .sort((a, b) => String(a.period_start).localeCompare(String(b.period_start)))
    .map((p) => ({
      week: String(p.period_start).slice(0, 10),
      count: p.rating_count,
      average: p.rating_count > 0 ? formatAverage(p.average_rating) : "—",
    }));
}

export function trendIsEmpty(periods) {
  return periods.every((p) => !p.rating_count);
}

// ---------------------------------------------------------------------------
// Recent reviews, what to change and common complaints (S4-01b). Messages,
// counts and review texts are shown exactly as the API returns them.

export const REVIEWS_LIMIT = 5;

export function reviewsUrl(itemid, limit = REVIEWS_LIMIT) {
  return `${productPath(itemid, "reviews")}?limit=${encodeURIComponent(limit)}`;
}

export function suggestionsUrl(itemid) {
  return productPath(itemid, "suggestions");
}

export function complaintsUrl(itemid) {
  return productPath(itemid, "complaints");
}

export function isReviews(body) {
  return isCount(body?.review_count) && Array.isArray(body?.reviews);
}

export function isSuggestions(body) {
  return Array.isArray(body?.suggestions);
}

export function isComplaints(body) {
  return isCount(body?.low_star_reviews) && Array.isArray(body?.complaints);
}

export const EMPTY_MORE = {
  reviews: "No reviews yet.",
  suggestions: "Nothing to change right now: no weak patterns found for this product.",
  complaints: "No low-star reviews to learn from.",
};

// "Showing the 5 most recent of 12 reviews." when there are more than shown.
export function reviewsCaption(shown, total) {
  return total > shown ? `Showing the ${shown} most recent of ${total} reviews.` : null;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function reviewDate(isoDay) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(isoDay));
  if (!match) return String(isoDay);
  return `${Number(match[3])} ${MONTHS[Number(match[2]) - 1]} ${match[1]}`;
}

// Stars as five glyphs (filled then empty) plus the words for screen readers.
export function starGlyphs(stars) {
  const n = Math.max(0, Math.min(5, Math.round(Number(stars) || 0)));
  return { glyphs: "★".repeat(n) + "☆".repeat(5 - n), label: `${n} out of 5 stars` };
}

export function formatShare(share) {
  return typeof share === "number" && Number.isFinite(share) ? `${Math.round(share * 100)}%` : "—";
}

// Complaint themes are fixed labels ("not as expected"); shown in sentence case.
export function themeLabel(theme) {
  const text = String(theme ?? "");
  return text ? text[0].toUpperCase() + text.slice(1) : text;
}
