// A tooltip for one chart row (S3-03c): values lead, labels follow. Text is
// rendered as React text, never as HTML.

export default function ChartTooltip({ id, title, rows, x, y }) {
  return (
    <div id={id} className="chart-tooltip" role="tooltip" style={{ left: x, top: y }}>
      <p className="chart-tooltip-title">{title}</p>
      {rows.map((row) => (
        <p key={row.label} className="chart-tooltip-row">
          <strong>{row.value}</strong> <span>{row.label}</span>
        </p>
      ))}
    </div>
  );
}

// Where to place the tooltip for a row: beside the pointer, or near the
// row's right side when it was reached by keyboard.
export function tooltipPosition(event, container, row) {
  const box = container.getBoundingClientRect();
  const rowBox = row.getBoundingClientRect();
  const x = event && "clientX" in event ? event.clientX - box.left + 12 : rowBox.width * 0.55;
  return { x: Math.min(x, box.width - 190), y: rowBox.bottom - box.top + 4 };
}
