import { useRef, useState } from "react";

import { COLORS, FIELDS, barWidth, niceMax, rowSummary, tooltipRows, valueLabel } from "../lib/chart.js";
import { productFullLabel, productLabel } from "../lib/catalog.js";
import { useCatalog } from "./CatalogContext.jsx";
import ChartTooltip, { tooltipPosition } from "./ChartTooltip.jsx";

// Ranked horizontal bars for the products panel (S3-03c): one bar per
// product, in the order the API returned them, for the sorted field. One
// series, so every bar is the same blue and there is no legend box.
export default function ProductBars({ products, sortBy }) {
  const container = useRef(null);
  const [hover, setHover] = useState(null);
  const catalog = useCatalog();
  const max = niceMax(Math.max(0, ...products.map((p) => p[sortBy] ?? 0)));
  const label = FIELDS.find((f) => f.field === sortBy)?.label ?? sortBy;

  function show(index, event) {
    const row = container.current?.querySelectorAll(".bar-row")[index];
    if (!row) return;
    setHover({ index, ...tooltipPosition(event, container.current, row) });
  }

  return (
    <div className="chart" ref={container} onPointerLeave={() => setHover(null)}>
      <p className="chart-caption muted">{label} per product</p>
      {products.map((p, index) => (
        <div
          key={p.itemid}
          className={`bar-row${hover?.index === index ? " is-active" : ""}`}
          tabIndex={0}
          role="img"
          aria-label={rowSummary(p, productFullLabel(catalog, p.itemid))}
          aria-describedby={hover?.index === index ? "product-bars-tooltip" : undefined}
          onPointerMove={(event) => show(index, event)}
          onFocus={() => show(index, null)}
          onBlur={() => setHover(null)}
        >
          <span className="bar-label">{productLabel(catalog, p.itemid)}</span>
          <span className="bar-track">
            {p[sortBy] !== null && p[sortBy] !== undefined && (
              <span
                className="bar"
                style={{ width: `${barWidth(p[sortBy], max)}%`, background: COLORS.bar }}
              />
            )}
            <span className="bar-value">{valueLabel(sortBy, p[sortBy])}</span>
          </span>
        </div>
      ))}
      {hover && products[hover.index] && (
        <ChartTooltip
          id="product-bars-tooltip"
          title={productFullLabel(catalog, products[hover.index].itemid)}
          rows={tooltipRows(products[hover.index])}
          x={hover.x}
          y={hover.y}
        />
      )}
    </div>
  );
}
