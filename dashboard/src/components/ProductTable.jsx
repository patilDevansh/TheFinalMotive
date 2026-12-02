import { useMemo, useState } from "react";

import { formatCount, formatRate } from "../lib/format.js";
import { SIZES, dateRange, funnelUrl } from "../lib/query.js";
import ProductBars from "./ProductBars.jsx";
import SegmentedControl from "./SegmentedControl.jsx";
import { productHref } from "../lib/route.js";
import { ProductName } from "./CatalogContext.jsx";
import useAnalytics from "./useAnalytics.js";
import ViewToggle from "./ViewToggle.jsx";
import { Empty, LoadError, Loading } from "./LoadState.jsx";

const COLUMNS = [
  { field: "views", label: "Views", format: formatCount },
  { field: "addtocarts", label: "Add-to-carts", format: formatCount },
  { field: "purchases", label: "Purchases", format: formatCount },
  { field: "view_to_cart_rate", label: "View → cart", format: formatRate },
  { field: "cart_to_purchase_rate", label: "Cart → purchase", format: formatRate },
];

const ORDER_OPTIONS = [
  ["top", "Top"],
  ["bottom", "Bottom"],
];

export const EMPTY_TABLE = "No products have events in this date range.";

export default function ProductTable({ storeKey = null }) {
  const [order, setOrder] = useState("top");
  const [n, setN] = useState(10);
  const [sortBy, setSortBy] = useState("views");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [view, setView] = useState("chart");

  const range = useMemo(() => dateRange(from, to), [from, to]);
  const url = range.error ? null : funnelUrl({ order, n, sortBy, start: range.start, end: range.end });
  const { status, data, error, retry } = useAnalytics(url, storeKey);
  const products = data?.products ?? [];

  function sortOn(field) {
    if (field === sortBy) setOrder(order === "top" ? "bottom" : "top");
    else setSortBy(field);
  }

  return (
    <section className="panel" aria-labelledby="products-title">
      <div className="panel-head">
        <div>
          <h2 id="products-title">Products</h2>
          <p className="muted">Which products perform and which don't, by the numbers shoppers produced.</p>
        </div>
        <ViewToggle view={view} onChange={setView} />
      </div>

      <div className="controls">
        <div className="field">
          <span>Show</span>
          <SegmentedControl label="Show" options={ORDER_OPTIONS} value={order} onChange={setOrder} />
        </div>
        <label>
          Products
          <select value={n} onChange={(e) => setN(Number(e.target.value))}>
            {SIZES.map((size) => (
              <option key={size} value={size}>
                {size}
              </option>
            ))}
          </select>
        </label>
        <label>
          Sort by
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            {COLUMNS.map((c) => (
              <option key={c.field} value={c.field}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <div className="range">
          <label>
            From
            <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
          </label>
          <label>
            To
            <input type="date" value={to} onChange={(e) => setTo(e.target.value)} />
          </label>
        </div>
      </div>

      {range.error && (
        <p className="state state-error" role="alert">
          {range.error}
        </p>
      )}
      {!range.error && status === "loading" && <Loading />}
      {!range.error && status === "error" && <LoadError error={error} onRetry={retry} />}
      {!range.error && status === "ready" && products.length === 0 && <Empty>{EMPTY_TABLE}</Empty>}

      {!range.error && status !== "error" && products.length > 0 && view === "chart" && (
        <ProductBars products={products} sortBy={sortBy} />
      )}

      {!range.error && status !== "error" && products.length > 0 && view === "table" && (
        <table>
          <thead>
            <tr>
              <th scope="col">Product</th>
              {COLUMNS.map((c) => (
                <th
                  key={c.field}
                  scope="col"
                  className="num"
                  aria-sort={c.field === sortBy ? (order === "top" ? "descending" : "ascending") : "none"}
                >
                  <button type="button" className="sort-button" onClick={() => sortOn(c.field)}>
                    {c.label}
                    {c.field === sortBy ? (order === "top" ? " ↓" : " ↑") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {products.map((p) => (
              <tr key={p.itemid}>
                <th scope="row">
                  <a href={productHref(p.itemid)}><ProductName itemid={p.itemid} /></a>
                </th>
                {COLUMNS.map((c) => (
                  <td key={c.field} className="num">
                    {c.format(p[c.field])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
