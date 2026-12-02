import { EMPTY_SUMMARY, SPARK_COLORS, SUMMARY_PATH, isSummary, kpiTiles, sparkPoints, tileSummary } from "../lib/summary.js";
import { Empty, LoadError, Loading } from "./LoadState.jsx";
import useAnalytics from "./useAnalytics.js";

const SPARK_W = 120;
const SPARK_H = 32;

function Sparkline({ values }) {
  const points = sparkPoints(values, SPARK_W, SPARK_H);
  if (!points.length) return null;
  const [lx, ly] = points[points.length - 1];
  return (
    <svg className="sparkline" viewBox={`0 0 ${SPARK_W} ${SPARK_H}`} width={SPARK_W} height={SPARK_H} aria-hidden="true">
      <polyline
        points={points.map(([x, y]) => `${x},${y}`).join(" ")}
        fill="none"
        stroke={SPARK_COLORS.line}
        strokeWidth="2"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <circle cx={lx} cy={ly} r="4" fill={SPARK_COLORS.latest} stroke="var(--surface)" strokeWidth="2" />
    </svg>
  );
}

// "Store at a glance" (S3-03e): the few numbers an owner checks first.
export default function StoreKpis({ storeKey }) {
  const { status, data, error, retry } = useAnalytics(SUMMARY_PATH, storeKey, isSummary);
  const empty = status === "ready" && data.totals.views === 0 && data.ratings.count === 0;

  return (
    <section className="kpis" aria-labelledby="kpis-title">
      <h2 id="kpis-title" className="visually-hidden">
        Store at a glance
      </h2>
      {status === "loading" && <Loading />}
      {status === "error" && <LoadError error={error} onRetry={retry} />}
      {empty && <Empty>{EMPTY_SUMMARY}</Empty>}
      {status === "ready" && !empty && (
        <ul className="kpi-row">
          {kpiTiles(data).map((tile) => (
            <li key={tile.key} className="kpi-tile" aria-label={tileSummary(tile)}>
              <p className="kpi-label">{tile.label}</p>
              <div className="kpi-main">
                <p className="kpi-value">{tile.value}</p>
                {tile.delta && <Sparkline values={tile.spark} />}
              </div>
              {tile.delta ? (
                <p className={`kpi-delta kpi-${tile.delta.direction}`}>{tile.delta.text}</p>
              ) : (
                <p className="kpi-note">{tile.note}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
