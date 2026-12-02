import { createContext, useContext, useMemo } from "react";

import { CATALOG_PATH, catalogIndex, hasName, isCatalog, itemLabel, productLabel } from "../lib/catalog.js";
import useAnalytics from "./useAnalytics.js";

// The store's catalog, loaded once after sign-in and shared (S3-03f). Until
// it loads, or if it fails, the index is null and labels read "Item <id>".
const CatalogContext = createContext(null);

export function CatalogProvider({ storeKey, children }) {
  const { status, data } = useAnalytics(storeKey ? CATALOG_PATH : null, storeKey, isCatalog);
  const index = useMemo(() => (status === "ready" ? catalogIndex(data) : null), [status, data]);
  return <CatalogContext.Provider value={index}>{children}</CatalogContext.Provider>;
}

export function useCatalog() {
  return useContext(CatalogContext);
}

// A function from item ID to the product's name (or "Item <id>").
export function useProductLabel() {
  const index = useCatalog();
  return (itemid) => productLabel(index, itemid);
}

// A table cell's product: the name, with the item number as a muted second line.
export function ProductName({ itemid }) {
  const index = useCatalog();
  if (!hasName(index, itemid)) return <span className="product-name">{itemLabel(itemid)}</span>;
  return (
    <>
      <span className="product-name">{productLabel(index, itemid)}</span>
      <span className="product-id">Item {itemid}</span>
    </>
  );
}
