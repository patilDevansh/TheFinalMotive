import { formatPrice, imageUrl } from "../catalog.js";

const LOW_STOCK = 5;

export default function ProductCard({ product }) {
  const out = product.stock === 0;
  const low = !out && product.stock <= LOW_STOCK;
  return (
    <a className="card" href={`#/p/${product.itemid}`}>
      <div className="card-media">
        <img src={imageUrl(product)} alt={product.name} loading="lazy" />
        {out && <span className="pill out">Out of stock</span>}
        {low && <span className="pill low">Only {product.stock} left</span>}
      </div>
      <div className="card-body">
        <span className="eyebrow">{product.category}</span>
        <span className="card-name">{product.name}</span>
        <div className="card-foot">
          <span className="card-price">{formatPrice(product.price)}</span>
          <span className="card-cta">View</span>
        </div>
      </div>
    </a>
  );
}
