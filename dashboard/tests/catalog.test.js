// S3-03f product name tests. Run with `npm test` in dashboard/ or through
// tests/test_S3_03f.py. Each test names the acceptance criterion it covers.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CATALOG_PATH,
  catalogIndex,
  hasName,
  isCatalog,
  productCategory,
  productFullLabel,
  productLabel,
  productSubtitle,
} from "../src/lib/catalog.js";
import { rowSummary } from "../src/lib/chart.js";

const BODY = {
  products: [
    { itemid: 257, name: "Rustic Bowl", category: "Pet" },
    { itemid: 461686, name: "Compact Mixing Bowl", category: "Kitchen" },
    { itemid: 9, name: "   ", category: "Kitchen" },
  ],
};
const INDEX = catalogIndex(BODY);

// Criterion 2 ------------------------------------------------------------

test("AC2 the catalog request and body check", () => {
  assert.equal(CATALOG_PATH, "/analytics/products/catalog");
  assert.equal(isCatalog(BODY), true);
  assert.equal(isCatalog({ products: [] }), true);
  assert.equal(isCatalog({}), false);
  assert.equal(isCatalog({ products: [{ itemid: "1", name: "x" }] }), false);
  assert.equal(isCatalog({ products: [{ itemid: 1 }] }), false);
});

test("AC2 catalogIndex maps every product", () => {
  assert.equal(INDEX.size, 3);
  assert.deepEqual(INDEX.get(461686), { name: "Compact Mixing Bowl", category: "Kitchen" });
});

test("AC2 productLabel gives the name, and Item <id> when missing or not loaded", () => {
  assert.equal(productLabel(INDEX, 461686), "Compact Mixing Bowl");
  assert.equal(productLabel(INDEX, "461686"), "Compact Mixing Bowl"); // route IDs may be strings
  assert.equal(productLabel(INDEX, 12), "Item 12");
  assert.equal(productLabel(INDEX, 9), "Item 9"); // a blank name is no name
  assert.equal(productLabel(null, 461686), "Item 461686");
  assert.equal(hasName(INDEX, 257), true);
  assert.equal(hasName(null, 257), false);
});

// Criterion 4 ------------------------------------------------------------

test("AC4 tooltips and accessible names carry the name and the item number", () => {
  assert.equal(productFullLabel(INDEX, 461686), "Compact Mixing Bowl (item 461686)");
  assert.equal(productFullLabel(null, 461686), "Item 461686");
  const product = { itemid: 461686, views: 285, addtocarts: 29, purchases: 15, view_to_cart_rate: 0.10175, cart_to_purchase_rate: 0.5172 };
  assert.match(rowSummary(product, productFullLabel(INDEX, 461686)), /^Compact Mixing Bowl \(item 461686\): Views 285, /);
  assert.match(rowSummary(product), /^Item 461686: Views 285, /);
});

// Criterion 5 ------------------------------------------------------------

test("AC5 the product page subtitle gives the item number and category", () => {
  assert.equal(productSubtitle(INDEX, 461686), "Item 461686 in Kitchen");
  assert.equal(productCategory(INDEX, 257), "Pet");
  assert.equal(productSubtitle(catalogIndex({ products: [{ itemid: 5, name: "Lamp" }] }), 5), "Item 5");
  assert.equal(productSubtitle(null, 461686), null);
});

// Criterion 6 ------------------------------------------------------------

test("AC6 without a catalog every label falls back to Item <id>", () => {
  for (const index of [null, undefined, catalogIndex({})]) {
    assert.equal(productLabel(index, 7), "Item 7");
    assert.equal(productFullLabel(index, 7), "Item 7");
    assert.equal(productSubtitle(index, 7), null);
  }
});
