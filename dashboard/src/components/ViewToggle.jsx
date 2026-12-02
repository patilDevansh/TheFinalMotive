// Chart / Table switch for a panel (S3-03c). The table is the chart's
// accessible twin: every value in the chart is also in the table.
export default function ViewToggle({ view, onChange }) {
  return (
    <div className="toggle" role="group" aria-label="View">
      {[
        ["chart", "Chart"],
        ["table", "Table"],
      ].map(([value, label]) => (
        <button key={value} type="button" aria-pressed={view === value} onClick={() => onChange(value)}>
          {label}
        </button>
      ))}
    </div>
  );
}
