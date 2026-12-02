// One style for every two-or-three-way switch on the dashboard (S3-03d):
// Top/Bottom, Rising/Falling, Chart/Table. Each option is a button that
// reports its state with aria-pressed.
export default function SegmentedControl({ label, options, value, onChange }) {
  return (
    <div className="segmented" role="group" aria-label={label}>
      {options.map(([optionValue, optionLabel]) => (
        <button
          key={optionValue}
          type="button"
          aria-pressed={value === optionValue}
          onClick={() => onChange(optionValue)}
        >
          {optionLabel}
        </button>
      ))}
    </div>
  );
}
