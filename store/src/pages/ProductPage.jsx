import { useState } from "react";

import { categoryBySlug, formatPrice, imageUrl, productById } from "../catalog.js";
import { ITEM_ATTRIBUTE, PLACEHOLDER_ID } from "../motive.js";
import NotFound from "./NotFound.jsx";

const LOW_STOCK = 5;

export default function ProductPage({ itemid, cart }) {
  const [added, setAdded] = useState(false);
  const product = productById(itemid);
  if (!product) return <NotFound />;

  const category = categoryBySlug(product.categorySlug);
  const feedback = product.feedback;
  const inStock = product.stock > 0;
  const stockClass = !inStock ? "stock out" : product.stock <= LOW_STOCK ? "stock low" : "stock";

  const addToCart = () => {
    cart.add(product.itemid);
    setAdded(true);
  };

  // The placeholder is empty: the Motive snippet fills it. Its key makes a
  // new product page start with a fresh, empty placeholder.
  const placeholder = { id: PLACEHOLDER_ID, [ITEM_ATTRIBUTE]: product.itemid };

  return (
    <article className="product" data-product-id={product.itemid}>
      <p className="crumbs">
        <a href="#/">Home</a> / <a href={`#/c/${category.slug}`}>{category.name}</a> / {product.name}
      </p>
      <div className="product-main">
        <img className="product-image" src={imageUrl(product)} alt={product.name} />
        <div className="product-info">
          <a className="eyebrow" href={`#/c/${category.slug}`}>{category.name}</a>
          <h1>{product.name}</h1>
          <p className="product-price">{formatPrice(product.price)}</p>
          <p className="product-rating">
            {feedback.ratingCount > 0 ? (
              <><span aria-hidden="true">★</span> {feedback.averageRating.toFixed(1)}/5 <span className="muted">from {feedback.ratingCount} {feedback.ratingCount === 1 ? "rating" : "ratings"}</span></>
            ) : "No ratings yet"}
          </p>
          <p className={stockClass}>
            {inStock ? `In stock (${product.stock} left)` : "Out of stock"}
          </p>
          <div className="buy-row">
            <button className="primary" onClick={addToCart} disabled={!inStock}>
              Add to cart
            </button>
          </div>
          {added && (
            <p className="added">
              <span>Added to your cart.</span> <a href="#/cart">View cart</a>
            </p>
          )}
          <ul className="assurances">
            <li><span aria-hidden="true">⛟</span> Free shipping on orders over $50</li>
            <li><span aria-hidden="true">↺</span> 30-day returns</li>
            <li><span aria-hidden="true">✓</span> Demo store: no payment is taken</li>
          </ul>
          <p className="sku">Product ID: {product.itemid}</p>
        </div>
      </div>

      <section className="customer-reviews" aria-labelledby="customer-reviews-title">
        <div className="review-heading">
          <div>
            <p className="eyebrow">From shoppers</p>
            <h2 id="customer-reviews-title">Customer reviews</h2>
          </div>
          {feedback.reviewCount > 0 && (
            <span className="muted">{feedback.reviewCount} written {feedback.reviewCount === 1 ? "review" : "reviews"}</span>
          )}
        </div>
        {feedback.reviews.length ? (
          <>
            <div className="review-list">
              {feedback.reviews.slice(0, 3).map((review) => (
                <blockquote className="review" key={review.id}>
                  <p className="review-stars">{review.stars}/5 stars</p>
                  <p>“{review.text}”</p>
                </blockquote>
              ))}
            </div>
            {feedback.reviews.length > 3 && (
              <details className="more-reviews">
                <summary>
                  <span className="reviews-closed">Show {feedback.reviewCount - 3} more reviews</span>
                  <span className="reviews-open">Hide extra reviews</span>
                </summary>
                <div className="review-list">
                  {feedback.reviews.slice(3).map((review) => (
                    <blockquote className="review" key={review.id}>
                      <p className="review-stars">{review.stars}/5 stars</p>
                      <p>“{review.text}”</p>
                    </blockquote>
                  ))}
                </div>
              </details>
            )}
          </>
        ) : (
          <p className="muted">No written reviews yet.</p>
        )}
      </section>

      <div key={product.itemid} {...placeholder}></div>
    </article>
  );
}
