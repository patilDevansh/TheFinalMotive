// Product names from the store's catalog (S3-03f), so the dashboard can name
// products instead of showing bare item numbers. When the catalog is missing
// or a product isn't in it, labels fall back to "Item <id>".

export const CATALOG_PATH = "/analytics/products/catalog";

export function isCatalog(body) {
  return (
    Array.isArray(body?.products) &&
    body.products.every((p) => Number.isInteger(p?.itemid) && typeof p?.name === "string")
  );
}

// Item ID -> { name, category }.
export function catalogIndex(body) {
  const index = new Map();
  for (const p of body?.products ?? []) {
    index.set(p.itemid, { name: p.name, category: p.category ?? null });
  }
  return index;
}

function entry(index, itemid) {
  const found = index?.get(Number(itemid));
  return found && found.name.trim() ? found : null;
}

export function itemLabel(itemid) {
  return `Item ${itemid}`;
}

// The product's name, or "Item <id>".
export function productLabel(index, itemid) {
  return entry(index, itemid)?.name.trim() ?? itemLabel(itemid);
}

export function hasName(index, itemid) {
  return entry(index, itemid) !== null;
}

export function productCategory(index, itemid) {
  return entry(index, itemid)?.category ?? null;
}

// For tooltips and accessible names: "Compact Mixing Bowl (item 461686)",
// or "Item 461686" without a name.
export function productFullLabel(index, itemid) {
  const found = entry(index, itemid);
  return found ? `${found.name.trim()} (item ${itemid})` : itemLabel(itemid);
}

// The product page's second line: "Item 461686 in Kitchen".
export function productSubtitle(index, itemid) {
  const found = entry(index, itemid);
  if (!found) return null;
  return found.category ? `Item ${itemid} in ${found.category}` : `Item ${itemid}`;
}
