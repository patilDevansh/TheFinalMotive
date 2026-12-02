import { categories, imageUrl, products, productsIn } from "../catalog.js";
import { COUNT_ATTRIBUTE, INTENTS_ATTRIBUTE, PLACEHOLDER_ID } from "../motive.js";
import ProductCard from "./ProductCard.jsx";

// How many recommendations the home page asks Motive for (the snippet's max).
export const HOME_RECOMMENDATIONS = 12;

const PERKS = [
  ["⛟", "Free shipping over $50", "On every order in the demo"],
  ["↺", "30-day returns", "No questions asked"],
  ["✦", "Picked for you", "Recommendations explain why"],
];

export default function HomePage({ account }) {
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

      <section className="for-you">
        <div className="section-head">
          <div>
            <p className="eyebrow">Picked for you</p>
            <h2>{account ? `Your recommendations, ${account.displayName}` : "Recommendations"}</h2>
            <p className="muted">
              {account
                ? "Ranked by Motive from what you've viewed, added to your cart and bought here."
                : "You're browsing as a guest, so these start with what's popular. "}
              {!account && <a href="#/account">Sign in as a demo shopper</a>}
              {!account && " to see picks from a real shopping history."}
            </p>
          </div>
        </div>
        <details className="how-picked">
          <summary>How are these picked?</summary>
          <ol>
            <li><strong>Your history.</strong> Motive looks at the products you've viewed, added to the cart and bought (a view counts 1, a cart 3, a purchase 5).</li>
            <li><strong>Candidates.</strong> It gathers about 200 products that are similar to those, or that other shoppers viewed in the same session.</li>
            <li><strong>Ranking.</strong> A trained model scores every candidate and the best ones come first. Out-of-stock products are skipped.</li>
            <li><strong>Reasons.</strong> Each card says why it's there, using only the evidence recorded for it. New shoppers see what's popular instead.</li>
            <li><strong>Your say.</strong> Surprise me, Go niche, Keep it familiar and Most popular nudge the ranking your way. Your history still does most of the work (85%), so the picks stay yours.</li>
          </ol>
        </details>
        {/* Empty: the Motive snippet fills it with this shopper's recommendations.
            The key gives a new placeholder when the shopper signs in or out. */}
        <div key={account ? account.visitorid : "guest"}
             {...{ id: PLACEHOLDER_ID, [COUNT_ATTRIBUTE]: HOME_RECOMMENDATIONS, [INTENTS_ATTRIBUTE]: "" }}></div>
      </section>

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
