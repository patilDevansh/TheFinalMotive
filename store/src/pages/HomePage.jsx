import { categories, imageUrl, products, productsIn } from "../catalog.js";
import ProductCard from "./ProductCard.jsx";

const PERKS = [
  ["⛟", "Free shipping over $50", "On every order in the demo"],
  ["↺", "30-day returns", "No questions asked"],
  ["✦", "Picked for you", "Recommendations explain why"],
];

export default function HomePage() {
  // One in-stock product from each of four departments.
  const featured = [0, 3, 6, 9]
    .map((i) => categories[i] && productsIn(categories[i].slug).find((p) => p.stock > 0))
    .filter(Boolean);

  return (
    <>
      <section className="hero">
        <div>
          <p className="eyebrow">New season · {products.length} essentials</p>
          <h1>Everyday goods for home, garden and the road</h1>
          <p>Twelve departments of well-made things, from kitchen bowls to camp chairs.</p>
          <div className="hero-ctas">
            <a className="primary button" href={`#/c/${categories[0].slug}`}>Start shopping</a>
            <a className="secondary button" href="#/account">Sign in as a demo shopper</a>
          </div>
        </div>
        <div className="hero-art" aria-hidden="true">
          {featured.map((p) => (
            <a key={p.itemid} href={`#/p/${p.itemid}`} tabIndex={-1}>
              <img src={imageUrl(p)} alt="" />
            </a>
          ))}
        </div>
      </section>

      <div className="perks">
        {PERKS.map(([icon, title, text]) => (
          <div className="perk" key={title}>
            <span className="perk-icon" aria-hidden="true">{icon}</span>
            <span><strong>{title}</strong><span className="muted">{text}</span></span>
          </div>
        ))}
      </div>

      <section>
        <div className="section-head">
          <div>
            <p className="eyebrow">Browse</p>
            <h2>Shop by department</h2>
          </div>
        </div>
        <div className="departments">
          {categories.map((c) => {
            const items = productsIn(c.slug);
            return (
              <a key={c.slug} className="department" href={`#/c/${c.slug}`}>
                {items[0] && <img src={imageUrl(items[0])} alt="" loading="lazy" />}
                <span>{c.name} <small>{items.length}</small></span>
              </a>
            );
          })}
        </div>
      </section>

      {categories.map((category) => (
        <section key={category.slug} className="shelf">
          <div className="shelf-head">
            <h2>{category.name}</h2>
            <a className="see-all" href={`#/c/${category.slug}`}>See all</a>
          </div>
          <div className="grid">
            {productsIn(category.slug).slice(0, 4).map((p) => (
              <ProductCard key={p.itemid} product={p} />
            ))}
          </div>
        </section>
      ))}
    </>
  );
}
