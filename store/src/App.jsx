import { useEffect, useLayoutEffect, useState } from "react";

import { categories } from "./catalog.js";
import { useCart } from "./cart.js";
import { applyShopperId, loadAccount, saveAccount } from "./shopper.js";
import AccountPage from "./pages/AccountPage.jsx";
import CartPage from "./pages/CartPage.jsx";
import CategoryPage from "./pages/CategoryPage.jsx";
import CheckoutPage from "./pages/CheckoutPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import NotFound from "./pages/NotFound.jsx";
import ProductPage from "./pages/ProductPage.jsx";
import SearchPage from "./pages/SearchPage.jsx";

// Hash routes: #/  #/c/<category>  #/p/<itemid>  #/search/<query>  #/cart  #/checkout  #/account
function useRoute() {
  const read = () => window.location.hash.replace(/^#/, "") || "/";
  const [path, setPath] = useState(read);
  useEffect(() => {
    const onChange = () => {
      setPath(read());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return path.split("/").filter(Boolean);
}

export default function App() {
  const route = useRoute();
  const cart = useCart();
  const [account, setAccount] = useState(loadAccount);

  // A layout effect sets the shopper ID on <body> in the same commit that adds
  // a new placeholder, before the snippet's observer sees it, so the first
  // request is already for the right shopper.
  useLayoutEffect(() => {
    saveAccount(account);
    applyShopperId(account);
  }, [account]);

  let page;
  const [section, id] = route;
  if (!section) page = <HomePage account={account} />;
  else if (section === "c") page = <CategoryPage slug={id} />;
  else if (section === "p") page = <ProductPage itemid={Number(id)} cart={cart} />;
  else if (section === "search") page = <SearchPage query={decodeURIComponent(id || "")} />;
  else if (section === "cart") page = <CartPage cart={cart} />;
  else if (section === "checkout") page = <CheckoutPage cart={cart} account={account} />;
  else if (section === "account") page = <AccountPage account={account} onChange={setAccount} />;
  else page = <NotFound />;

  const search = (event) => {
    event.preventDefault();
    const query = new FormData(event.target).get("q").trim();
    if (query) window.location.hash = `#/search/${encodeURIComponent(query)}`;
  };

  return (
    <div className="shell">
      <div className="announce">Free shipping on orders over $50 · 30-day returns</div>
      <header className="header">
        <div className="header-inner">
          <a className="brand" href="#/">
            <span className="brand-mark" aria-hidden="true">H</span>
            Hearth &amp; Field
          </a>
          <form className="search" role="search" onSubmit={search}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" />
            </svg>
            <input name="q" type="search" placeholder="Search lanterns, bowls, planners…" aria-label="Search products"
                   key={route[0] === "search" ? route[1] : "none"}
                   defaultValue={route[0] === "search" ? decodeURIComponent(route[1] || "") : ""} />
          </form>
          <nav className="actions">
            <a href="#/account">{account ? account.displayName : "Sign in"}</a>
            <a href="#/cart" className="cart-link">
              Cart{cart.count > 0 && <span className="badge">{cart.count}</span>}
            </a>
          </nav>
        </div>
        <nav className="categories" aria-label="Categories">
          {categories.map((c) => (
            <a key={c.slug} href={`#/c/${c.slug}`}
               className={route[0] === "c" && route[1] === c.slug ? "active" : ""}>
              {c.name}
            </a>
          ))}
        </nav>
      </header>
      <main className="main">{page}</main>
      <footer className="footer">
        <div className="footer-inner">
          <div>
            <h3>Hearth &amp; Field</h3>
            <p className="muted">Everyday goods for home, garden and the road.</p>
          </div>
          <div>
            <h3>Shop</h3>
            <ul>
              {categories.slice(0, 6).map((c) => <li key={c.slug}><a href={`#/c/${c.slug}`}>{c.name}</a></li>)}
            </ul>
          </div>
          <div>
            <h3>Account</h3>
            <ul>
              <li><a href="#/account">{account ? "Your account" : "Sign in"}</a></li>
              <li><a href="#/cart">Cart</a></li>
            </ul>
          </div>
        </div>
        <p className="footer-note">
          A mock store for the Motive demo. Products, prices and stock are made up.
        </p>
      </footer>
    </div>
  );
}
