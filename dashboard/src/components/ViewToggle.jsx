import SegmentedControl from "./SegmentedControl.jsx";

// Chart / Table switch for a panel (S3-03c). The table is the chart's
// accessible twin: every value in the chart is also in the table.
export const VIEW_OPTIONS = [
  ["chart", "Chart"],
  ["table", "Table"],
];

export default function ViewToggle({ view, onChange }) {
  return <SegmentedControl label="View" options={VIEW_OPTIONS} value={view} onChange={onChange} />;
}
