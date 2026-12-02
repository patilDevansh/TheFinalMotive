// S4-01b product page logic tests: recent reviews, what to change and common
// complaints. Run with `npm test` in dashboard/ or through tests/test_S4_01b.py.

import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError, MESSAGES, getJson } from "../src/lib/api.js";
import {
  EMPTY_MORE,
  complaintsUrl,
  formatShare,
  isComplaints,
  isReviews,
  isSuggestions,
  reviewDate,
  reviewsCaption,
  reviewsUrl,
  starGlyphs,
  suggestionsUrl,
  themeLabel,
} from "../src/lib/productApi.js";

function fakeFetch(status, body) {
  return async () => ({ ok: status >= 200 && status < 300, status, json: async () => body });
}

// Criterion 3: recent reviews ---------------------------------------------

test("AC3 reviews request asks for the 5 most recent", () => {
  assert.equal(reviewsUrl(234857), "/analytics/products/234857/reviews?limit=5");
  assert.equal(reviewsUrl(234857, 10), "/analytics/products/234857/reviews?limit=10");
});

test("AC3 the caption says how many of the total are shown", () => {
  assert.equal(reviewsCaption(5, 6), "Showing the 5 most recent of 6 reviews.");
  assert.equal(reviewsCaption(3, 3), null);
  assert.equal(reviewsCaption(0, 0), null);
});

test("AC3 dates and stars", () => {
  assert.equal(reviewDate("2026-11-02"), "2 Nov 2026");
  assert.equal(reviewDate("2026-09-20"), "20 Sep 2026");
  assert.deepEqual(starGlyphs(4), { glyphs: "★★★★☆", label: "4 out of 5 stars" });
  assert.deepEqual(starGlyphs(1), { glyphs: "★☆☆☆☆", label: "1 out of 5 stars" });
  assert.equal(EMPTY_MORE.reviews, "No reviews yet.");
});

// Criterion 4: what to change ---------------------------------------------

test("AC4 suggestions request and empty message", () => {
  assert.equal(suggestionsUrl(13142), "/analytics/products/13142/suggestions");
  assert.equal(EMPTY_MORE.suggestions, "Nothing to change right now: no weak patterns found for this product.");
});

// Criterion 5: common complaints ------------------------------------------

test("AC5 complaints request, share and theme labels", () => {
  assert.equal(complaintsUrl(234857), "/analytics/products/234857/complaints");
  assert.equal(formatShare(1), "100%");
  assert.equal(formatShare(0.5), "50%");
  assert.equal(formatShare(null), "—");
  assert.equal(themeLabel("not as expected"), "Not as expected");
  assert.equal(themeLabel(""), "");
  assert.equal(EMPTY_MORE.complaints, "No low-star reviews to learn from.");
});

// Criterion 6: body checks and errors --------------------------------------

test("AC6 body checks accept the API shapes", () => {
  assert.equal(isReviews({ itemid: 1, review_count: 0, reviews: [] }), true);
  assert.equal(isSuggestions({ itemid: 1, suggestions: [] }), true);
  assert.equal(isComplaints({ itemid: 1, low_star_reviews: 0, complaints: [] }), true);
});

test("AC6 bodies that fail their check are unexpected", async () => {
  for (const [check, body] of [
    [isReviews, { reviews: [] }],
    [isSuggestions, { suggestions: "none" }],
    [isComplaints, { complaints: [] }],
  ]) {
    await assert.rejects(getJson("/x", { fetchImpl: fakeFetch(200, body), check }), (err) => {
      assert.ok(err instanceof ApiError);
      assert.equal(err.message, MESSAGES.unexpected);
      return true;
    });
  }
});
