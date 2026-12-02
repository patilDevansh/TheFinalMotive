import { useEffect } from "react";

import { formatCount } from "../lib/format.js";
import {
  EMPTY_MORE,
  REVIEWS_LIMIT,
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
} from "../lib/productApi.js";
import { Empty, LoadError, Loading } from "./LoadState.jsx";
import useAnalytics from "./useAnalytics.js";

// The product page's reviews and what-to-change sections (S4-01b). Every
// message, count and review text is shown exactly as the API returns it.

// A 404 means the product isn't in this store: the page shows one "not
// found" message (S4-01). Other errors can be retried.
function InsightError({ error, onRetry, onNotFound }) {
  const notFound = error?.status === 404;
  useEffect(() => {
    if (notFound && onNotFound) onNotFound();
  }, [notFound, onNotFound]);
  if (notFound) return null;
  return <LoadError error={error} onRetry={onRetry} />;
}

export function SuggestionsSection({ itemid, storeKey, onNotFound }) {
  const { status, data, error, retry } = useAnalytics(suggestionsUrl(itemid), storeKey, isSuggestions);
  return (
    <section className="panel" aria-labelledby="suggestions-title">
      <div className="panel-head">
        <div>
          <h2 id="suggestions-title">What to change</h2>
          <p className="muted">Weak spots the store's own numbers point to.</p>
        </div>
      </div>
      {status === "loading" && <Loading />}
      {status === "error" && <InsightError error={error} onRetry={retry} onNotFound={onNotFound} />}
      {status === "ready" && data.suggestions.length === 0 && <Empty>{EMPTY_MORE.suggestions}</Empty>}
      {status === "ready" && data.suggestions.length > 0 && (
        <ul className="suggestion-list">
          {data.suggestions.map((s, index) => (
            <li key={`${s.rule}-${index}`}>{s.message}</li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function ComplaintsSection({ itemid, storeKey, onNotFound }) {
  const { status, data, error, retry } = useAnalytics(complaintsUrl(itemid), storeKey, isComplaints);
  return (
    <section className="panel" aria-labelledby="complaints-title">
      <div className="panel-head">
        <div>
          <h2 id="complaints-title">Common complaints</h2>
          <p className="muted">Themes in its 1- and 2-star reviews.</p>
        </div>
      </div>
      {status === "loading" && <Loading />}
      {status === "error" && <InsightError error={error} onRetry={retry} onNotFound={onNotFound} />}
      {status === "ready" && data.complaints.length === 0 && <Empty>{EMPTY_MORE.complaints}</Empty>}
      {status === "ready" && data.complaints.length > 0 && (
        <ul className="complaint-list">
          {data.complaints.map((c) => (
            <li key={c.theme}>
              <p className="complaint-head">
                <span className="complaint-theme">{themeLabel(c.theme)}</span>
                <span className="complaint-count">
                  {formatCount(c.count)} of {formatCount(data.low_star_reviews)} low-star reviews ({formatShare(c.share)})
                </span>
              </p>
              {c.examples.map((example) => (
                <blockquote key={example}>{example}</blockquote>
              ))}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function ReviewsSection({ itemid, storeKey, onNotFound }) {
  const { status, data, error, retry } = useAnalytics(reviewsUrl(itemid), storeKey, isReviews);
  const caption = status === "ready" ? reviewsCaption(data.reviews.length, data.review_count) : null;
  return (
    <section className="panel" aria-labelledby="reviews-title">
      <div className="panel-head">
        <div>
          <h2 id="reviews-title">Recent reviews</h2>
          <p className="muted">{caption ?? `The ${REVIEWS_LIMIT} most recent reviews, newest first.`}</p>
        </div>
      </div>
      {status === "loading" && <Loading />}
      {status === "error" && <InsightError error={error} onRetry={retry} onNotFound={onNotFound} />}
      {status === "ready" && data.reviews.length === 0 && <Empty>{EMPTY_MORE.reviews}</Empty>}
      {status === "ready" && data.reviews.length > 0 && (
        <ul className="review-list">
          {data.reviews.map((r) => {
            const stars = starGlyphs(r.stars);
            return (
              <li key={r.review_id}>
                <p className="review-meta">
                  <span className="review-stars" aria-hidden="true">
                    {stars.glyphs}
                  </span>
                  <span className="visually-hidden">{stars.label}</span>
                  <time dateTime={r.date}>{reviewDate(r.date)}</time>
                </p>
                <p className="review-text">{r.text}</p>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
