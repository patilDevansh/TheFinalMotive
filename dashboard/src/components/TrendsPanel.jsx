import { useEffect, useState } from "react";

import { formatChange, formatCount } from "../lib/format.js";
import { trendsUrl } from "../lib/query.js";
import MoversDumbbell from "./MoversDumbbell.jsx";
import { productHref } from "../lib/route.js";
import SegmentedControl from "./SegmentedControl.jsx";
import { ProductName } from "./CatalogContext.jsx";
import useAnalytics from "./useAnalytics.js";
import ViewToggle from "./ViewToggle.jsx";
import { Empty, LoadError, Loading } from "./LoadState.jsx";

const DIRECTION_OPTIONS = [
  ["rising", "Rising"],
  ["falling", "Falling"],
];

const METRIC_LABELS = { views: "Views", addtocarts: "Add-to-carts", purchases: "Purchases" };

export function emptyTrends(direction) {
  return `No products are ${direction} this week.`;
}

export default function TrendsPanel({ storeKey = null, onAsOf = undefined }) {
  const [direction, setDirection] = useState("rising");
  const [metric, setMetric] = useState("views");
  const [view, setView] = useState("chart");
  const { status, data, error, retry } = useAnalytics(trendsUrl({ direction, metric, n: 10 }), storeKey);
  const products = data?.products ?? [];
  const asOf = data?.as_of ?? null;

  // The overview header says how recent the data is (S3-03d).
  useEffect(() => {
    if (asOf && onAsOf) onAsOf(asOf);
  }, [asOf, onAsOf]);

  return (
    <section className="panel" aria-labelledby="trends-title">
      <div className="panel-head">
        <div>
          <h2 id="trends-title">Rising and falling</h2>
          <p className="muted">This week compared with the week before.</p>
        </div>
        <ViewToggle view={view} onChange={setView} />
      </div>

      <div className="controls">
        <div className="field">
          <span>Direction</span>
          <SegmentedControl label="Direction" options={DIRECTION_OPTIONS} value={direction} onChange={setDirection} />
        </div>
        <label>
          Metric
          <select value={metric} onChange={(e) => setMetric(e.target.value)}>
            {Object.entries(METRIC_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {status === "loading" && <Loading />}
      {status === "error" && <LoadError error={error} onRetry={retry} />}
      {status === "ready" && products.length === 0 && <Empty>{emptyTrends(direction)}</Empty>}

      {status !== "error" && products.length > 0 && view === "chart" && (
        <MoversDumbbell products={products} metricLabel={METRIC_LABELS[metric]} />
      )}

      {status !== "error" && products.length > 0 && view === "table" && (
        <table>
          <thead>
            <tr>
              <th scope="col">Product</th>
              <th scope="col" className="num">This week</th>
              <th scope="col" className="num">Previous week</th>
              <th scope="col" className="num">Change</th>
            </tr>
          </thead>
          <tbody>
            {products.map((p) => (
              <tr key={p.itemid}>
                <th scope="row">
                  <a href={productHref(p.itemid)}><ProductName itemid={p.itemid} /></a>
                </th>
                <td className="num">{formatCount(p.current)}</td>
                <td className="num">{formatCount(p.previous)}</td>
                <td className={`num ${p.change < 0 ? "down" : "up"}`}>{formatChange(p.change, p.pct_change)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
