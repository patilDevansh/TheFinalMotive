import { products } from "../catalog.js";
import ProductCard from "./ProductCard.jsx";

export function searchProducts(query) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return products.filter((p) => {
    const text = `${p.name} ${p.category}`.toLowerCase();
    return words.every((w) => text.includes(w));
  });
}

export default function SearchPage({ query }) {
  const results = searchProducts(query);
  return (
    <section>
      <div className="page-intro">
        <div>
          <p className="eyebrow">Search</p>
          <h1>“{query}”</h1>
        </div>
        <p className="muted">{results.length} {results.length === 1 ? "product" : "products"}</p>
      </div>
      {results.length ? (
        <div className="grid">
          {results.map((p) => <ProductCard key={p.itemid} product={p} />)}
        </div>
      ) : (
        <div className="empty">
          <h2>Nothing matched</h2>
          <p className="muted">Try a product type like “lantern” or a department like “Garden”.</p>
          <a href="#/">Back to the shop</a>
        </div>
      )}
    </section>
  );
}
