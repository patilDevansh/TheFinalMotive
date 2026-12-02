import { useRef, useState } from "react";

import { COLORS, axisTicks, barWidth, moverRows, niceMax } from "../lib/chart.js";
import { formatCount } from "../lib/format.js";
import { productFullLabel, productLabel } from "../lib/catalog.js";
import { useCatalog } from "./CatalogContext.jsx";
import ChartTooltip, { tooltipPosition } from "./ChartTooltip.jsx";

// Before -> after per product for the rising and falling panel (S3-03c):
// previous week (light dot) and this week (dark dot) on one shared scale,
// joined by a line, with the change printed at the end of the row.
export default function MoversDumbbell({ products, metricLabel }) {
  const container = useRef(null);
  const [hover, setHover] = useState(null);
  const catalog = useCatalog();
  const rows = moverRows(products);
  const max = niceMax(Math.max(0, ...rows.flatMap((r) => [r.previous, r.current])));

  function show(index, event) {
    const row = container.current?.querySelectorAll(".dumbbell-row")[index];
    if (!row) return;
    setHover({ index, ...tooltipPosition(event, container.current, row) });
  }

  return (
    <div className="chart" ref={container} onPointerLeave={() => setHover(null)}>
      <ul className="chart-legend" aria-label="Legend">
        <li>
          <span className="legend-dot" style={{ background: COLORS.previous }} /> Previous week
        </li>
        <li>
          <span className="legend-dot" style={{ background: COLORS.current }} /> This week
        </li>
      </ul>
      {rows.map((r, index) => {
        const a = barWidth(r.previous, max);
        const b = barWidth(r.current, max);
        return (
          <div
            key={r.itemid}
            className={`dumbbell-row${hover?.index === index ? " is-active" : ""}`}
            tabIndex={0}
            role="img"
            aria-label={`${productFullLabel(catalog, r.itemid)}: ${metricLabel} previous week ${formatCount(r.previous)}, this week ${formatCount(r.current)}, change ${r.change}`}
            aria-describedby={hover?.index === index ? "movers-tooltip" : undefined}
            onPointerMove={(event) => show(index, event)}
            onFocus={() => show(index, null)}
            onBlur={() => setHover(null)}
          >
            <span className="bar-label">{productLabel(catalog, r.itemid)}</span>
            <span className="dumbbell-track">
              {axisTicks(max).map((t) => (
                <span key={t} className="dumbbell-grid" style={{ left: `${barWidth(t, max)}%` }} />
              ))}
              <span
                className="dumbbell-line"
                style={{ left: `${Math.min(a, b)}%`, width: `${Math.abs(b - a)}%`, background: COLORS.previous }}
              />
              <span className="dumbbell-dot" style={{ left: `${a}%`, background: COLORS.previous }} />
              <span className="dumbbell-dot" style={{ left: `${b}%`, background: COLORS.current }} />
            </span>
            <span className="dumbbell-change">{r.change}</span>
          </div>
        );
      })}
      <div className="dumbbell-axis" aria-hidden="true">
        <span />
        <span className="dumbbell-ticks">
          {axisTicks(max).map((t) => (
            <span key={t} style={{ left: `${barWidth(t, max)}%` }}>
              {formatCount(t)}
            </span>
          ))}
        </span>
        <span />
      </div>
      {hover && rows[hover.index] && (
        <ChartTooltip
          id="movers-tooltip"
          title={`${metricLabel} for ${productFullLabel(catalog, rows[hover.index].itemid)}`}
          rows={[
            { label: "This week", value: formatCount(rows[hover.index].current) },
            { label: "Previous week", value: formatCount(rows[hover.index].previous) },
            { label: "Change", value: rows[hover.index].change },
          ]}
          x={hover.x}
          y={hover.y}
        />
      )}
    </div>
  );
}
