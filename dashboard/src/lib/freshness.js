// The overview header's line about how recent the numbers are (S3-03d).
const DATE = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

export const NO_DATE = "Views, add-to-carts and purchases from your store.";

export function freshness(asOf) {
  if (!asOf) return NO_DATE;
  const date = new Date(asOf);
  if (Number.isNaN(date.getTime())) return NO_DATE;
  return `Shopper activity up to ${DATE.format(date)}.`;
}
