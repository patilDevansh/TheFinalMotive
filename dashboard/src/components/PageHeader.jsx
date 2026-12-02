import { freshness } from "../lib/freshness.js";

// The overview's page header (S3-03d): what this page is and how recent the
// numbers are, so the owner knows what they're looking at before reading it.
export default function PageHeader({ asOf }) {
  return (
    <div className="page-header">
      <h1>Store overview</h1>
      <p>{freshness(asOf)}</p>
    </div>
  );
}
