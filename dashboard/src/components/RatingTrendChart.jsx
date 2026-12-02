import { useRef, useState } from "react";

import { COLORS, niceMax } from "../lib/chart.js";
import { formatCount } from "../lib/format.js";
import { STAR_TICKS, averagePosition, chartWeeks, countHeight, trendSummary } from "../lib/trendChart.js";
import ChartTooltip, { tooltipPosition } from "./ChartTooltip.jsx";

// Two small charts on one week axis (S4-01c): the weekly average rating as a
// dot on a fixed 1-5 scale, and the number of ratings as a column below it.
// No line joins the dots, so empty weeks don't imply a value; one series per
// chart, so one blue and no legend box.
export default function RatingTrendChart({ periods }) {
  const container = useRef(null);
  const [hover, setHover] = useState(null);
  const weeks = chartWeeks(periods);
  const max = niceMax(Math.max(0, ...weeks.map((w) => w.count)));

  function show(index, event) {
    const column = container.current?.querySelectorAll(".trend-week")[index];
    if (!column) return;
    setHover({ index, ...tooltipPosition(event, container.current, column) });
  }

  return (
    <div className="chart trend-chart" ref={container} onPointerLeave={() => setHover(null)}>
      <div className="trend-grid" style={{ "--weeks": weeks.length }}>
        <p className="chart-caption trend-caption-avg">Average rating</p>
        <div className="trend-axis-avg" aria-hidden="true">
          {STAR_TICKS.map((t) => (
            <span key={t} style={{ bottom: `${averagePosition(t)}%` }}>
              {t}
            </span>
          ))}
        </div>
        <div className="trend-gridlines" aria-hidden="true">
          {STAR_TICKS.map((t) => (
            <span key={t} style={{ bottom: `${averagePosition(t)}%`, background: COLORS.grid }} />
          ))}
        </div>
        <p className="chart-caption trend-caption-count">Ratings per week</p>

        {weeks.map((w, index) => (
          <div
            key={w.week}
            className={`trend-week${hover?.index === index ? " is-active" : ""}${index % 3 === 0 ? "" : " minor"}`}
            style={{ gridColumn: index + 2 }}
            tabIndex={0}
            role="img"
            aria-label={trendSummary(w)}
            aria-describedby={hover?.index === index ? "trend-tooltip" : undefined}
            onPointerMove={(event) => show(index, event)}
            onFocus={() => show(index, null)}
            onBlur={() => setHover(null)}
          >
            <span className="trend-avg-cell">
              {w.average !== null && (
                <span
                  className="trend-dot"
                  style={{ bottom: `${averagePosition(w.average)}%`, background: COLORS.bar }}
                />
              )}
            </span>
            <span className="trend-count-cell">
              {w.count > 0 && (
                <>
                  <span className="trend-column" style={{ height: `${countHeight(w.count, max)}%`, background: COLORS.bar }} />
                  <span className="trend-count-value" style={{ bottom: `calc(${countHeight(w.count, max)}% + 2px)` }}>
                    {formatCount(w.count)}
                  </span>
                </>
              )}
            </span>
            <span className="trend-label">{w.label}</span>
          </div>
        ))}
      </div>
      {hover && weeks[hover.index] && (
        <ChartTooltip
          id="trend-tooltip"
          title={`Week of ${weeks[hover.index].label}`}
          rows={[
            { label: "Ratings", value: formatCount(weeks[hover.index].count) },
            { label: "Average", value: weeks[hover.index].averageText },
          ]}
          x={hover.x}
          y={hover.y}
        />
      )}
    </div>
  );
}
