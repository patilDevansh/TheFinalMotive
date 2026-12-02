// The store's only calls into Motive (docs/SNIPPET_CONTRACT.md).
//
// Add-to-cart and purchase call the snippet's function; the snippet sends
// page views itself. The store's own code never calls Motive's backend.

export const PLACEHOLDER_ID = "motive-recommendations";
export const ITEM_ATTRIBUTE = "data-motive-itemid";
export const COUNT_ATTRIBUTE = "data-motive-count";
// Present (any value) to show the shopper intent buttons: Surprise me, Go niche, ...
export const INTENTS_ATTRIBUTE = "data-motive-intents";

export function track(event, itemid) {
  if (window.Motive && typeof window.Motive.track === "function") {
    window.Motive.track(event, itemid);
  }
}

export function trackAddToCart(itemid) {
  track("addtocart", itemid);
}

export function trackPurchase(itemid) {
  track("transaction", itemid);
}
