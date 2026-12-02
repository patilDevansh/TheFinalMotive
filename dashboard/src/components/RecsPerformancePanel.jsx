import { useState } from "react";

import { formatCount, formatRate } from "../lib/format.js";
import {
  EMPTY_RECS,
  OBSERVED_NOTE,
  PERIODS,
  PERIOD_LABELS,
  hasActivity,
  recsPerformanceUrl,
  summaryTiles,
} from "../lib/recsPerformance.js";
import SegmentedControl from "./SegmentedControl.jsx";
import useAnalytics from "./useAnalytics.js";
import { Empty, LoadError, Loading } from "./LoadState.jsx";
import { ProductName } from "./CatalogContext.jsx";

// How often Motive's recommendations were shown and clicked (S4-02b).
// Observed numbers only: nothing here claims extra sales.

const PERIOD_OPTIONS = PERIODS.map((p) => [p, PERIOD_LABELS[p]]);

const TILES_STYLE = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
  gap: "0.75rem",
  margin: "1rem 0",
};
const TILE_STYLE = { border: "1px solid rgba(0,0,0,.1)", borderRadius: "10px", padding: "0.75rem 1rem" };
const TILE_VALUE_STYLE = { fontSize: "1.5rem", fontWeight: 600, margin: 0 };

export default function RecsPerformancePanel({ storeKey = null }) {
  const [period, setPeriod] = useState("all");
  const { status, data, error, retry } = useAnalytics(recsPerformanceUrl({ period, n: 10 }), storeKey);
  const products = data?.products ?? [];

  return (
    <section className="panel" aria-labelledby="recs-performance-title">
      <div className="panel-head">
        <h2 id="recs-performance-title">Recommendation performance</h2>
        <p className="muted">{OBSERVED_NOTE}</p>
      </div>

      <div className="controls">
        <SegmentedControl label="Period" options={PERIOD_OPTIONS} value={period} onChange={setPeriod} />
      </div>

      {status === "loading" && <Loading />}
      {status === "error" && <LoadError error={error} onRetry={retry} />}
      {status === "ready" && !hasActivity(data) && <Empty>{EMPTY_RECS}</Empty>}

      {status === "ready" && hasActivity(data) && (
        <>
          <dl style={TILES_STYLE}>
            {summaryTiles(data).map((tile) => (
              <div key={tile.label} style={TILE_STYLE}>
                <dt className="muted">{tile.label}</dt>
                <dd style={TILE_VALUE_STYLE}>{tile.value}</dd>
              </div>
            ))}
          </dl>

          {products.length > 0 && (
            <table>
              <caption className="muted">Most-shown recommended products</caption>
              <thead>
                <tr>
                  <th scope="col">Product</th>
                  <th scope="col" className="num">Shown</th>
                  <th scope="col" className="num">Clicked</th>
                  <th scope="col" className="num">Click-through rate</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.itemid}>
                    <th scope="row"><ProductName itemid={p.itemid} /></th>
                    <td className="num">{formatCount(p.impressions)}</td>
                    <td className="num">{formatCount(p.clicks)}</td>
                    <td className="num">{formatRate(p.click_through_rate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </section>
  );
}
