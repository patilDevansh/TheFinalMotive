/*
 * Motive snippet (S3-01). Served at {MOTIVE_HOST}/snippet.js.
 *
 * A store adds, per docs/SNIPPET_CONTRACT.md:
 *   <script src="{MOTIVE_HOST}/snippet.js" data-motive-store="{STORE_KEY}" async></script>
 *   <div id="motive-recommendations" data-motive-itemid="{ITEMID}"></div>   (product pages)
 *   <div id="motive-recommendations" data-motive-count="12"></div>          (other pages)
 *
 * Without data-motive-itemid the placeholder shows the shopper's own
 * recommendations. data-motive-count asks for 1 to 12 of them (default 4).
 * data-motive-intents adds buttons (Surprise me, Go niche, Keep it familiar,
 * Most popular) that let a shopper with history steer those recommendations.
 *
 * The snippet:
 *   - reads the shopper ID (data-motive-visitorid on <body>, else the
 *     motive_vid cookie, else a new guest ID it stores in that cookie);
 *   - sends a view for each product page it sees;
 *   - fills the placeholder with recommended products and a one-line reason
 *     each, and leaves the page unchanged if anything goes wrong;
 *   - provides window.Motive.track(event, itemid) for add-to-cart and
 *     purchase, and sends any calls the store queued before it loaded.
 */
(function () {
  "use strict";

  var PLACEHOLDER_ID = "motive-recommendations";
  var ITEM_ATTRIBUTE = "data-motive-itemid";
  var COUNT_ATTRIBUTE = "data-motive-count";
  var MAX_RECOMMENDATIONS = 12;
  var VISITOR_ATTRIBUTE = "data-motive-visitorid";
  var STORE_ATTRIBUTE = "data-motive-store";
  var GUEST_COOKIE = "motive_vid";
  var GUEST_ID_MIN = 10000000;
  var GUEST_ID_MAX = 9007199254740991; // 2**53 - 1
  var TRACKED_EVENTS = { addtocart: true, transaction: true };
  var RECOMMENDATIONS = 4;
  var INTENTS_ATTRIBUTE = "data-motive-intents";
  // Presets the API accepts as ?intent= (INTENT_PRESETS in src/snippet_contract.py).
  var INTENTS = [
    { id: "surprise", label: "Surprise me", note: "Leaning toward picks unlike your usual ones." },
    { id: "niche", label: "Go niche", note: "Leaning toward less-known products." },
    { id: "familiar", label: "Keep it familiar", note: "Leaning toward picks close to what you like." },
    { id: "popular", label: "Most popular", note: "Leaning toward what other shoppers love." },
  ];
  var INTENT_FOOTNOTE = " Your history still does most of the ranking.";

  // ---------------------------------------------------------------
  // Where Motive is and which store this is
  // ---------------------------------------------------------------

  var script =
    document.currentScript ||
    document.querySelector("script[" + STORE_ATTRIBUTE + "][src*='snippet.js']");
  if (!script) return;

  var host = new URL(script.src, window.location.href).origin;
  var store = script.getAttribute(STORE_ATTRIBUTE);
  if (!store) return;

  // ---------------------------------------------------------------
  // Shopper ID (resolve_visitorid in src/snippet_contract.py)
  // ---------------------------------------------------------------

  function asId(value) {
    if (value == null) return null;
    var text = String(value).trim();
    if (!/^\d+$/.test(text)) return null;
    var number = Number(text);
    return number <= GUEST_ID_MAX ? number : null;
  }

  function readCookie(name) {
    var parts = document.cookie ? document.cookie.split("; ") : [];
    for (var i = 0; i < parts.length; i++) {
      var eq = parts[i].indexOf("=");
      if (parts[i].slice(0, eq) === name) return decodeURIComponent(parts[i].slice(eq + 1));
    }
    return null;
  }

  function newGuestId() {
    var random = new Uint32Array(2);
    window.crypto.getRandomValues(random);
    var value = (random[0] * 2097152 + (random[1] >>> 11)) % (GUEST_ID_MAX - GUEST_ID_MIN);
    return GUEST_ID_MIN + value;
  }

  function visitorId() {
    var loggedIn = asId(document.body && document.body.getAttribute(VISITOR_ATTRIBUTE));
    if (loggedIn !== null) return loggedIn;

    var guest = asId(readCookie(GUEST_COOKIE));
    if (guest !== null && guest >= GUEST_ID_MIN) return guest;

    var id = newGuestId();
    document.cookie =
      GUEST_COOKIE + "=" + id + "; path=/; max-age=31536000; SameSite=Lax";
    return id;
  }

  // ---------------------------------------------------------------
  // Events (standard event format, POST /events)
  // ---------------------------------------------------------------

  function send(event, itemid) {
    var id = asId(itemid);
    if (id === null) return;
    var body = {
      timestamp: Date.now(),
      visitorid: visitorId(),
      event: event,
      itemid: id,
    };
    try {
      fetch(host + "/events", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Motive-Key": store },
        body: JSON.stringify(body),
        keepalive: true,
      }).catch(function () {});
    } catch (e) {
      /* never break the store's page */
    }
  }

  function track(event, itemid) {
    if (TRACKED_EVENTS[event]) send(event, itemid);
  }

  // Report rendered recommendations and product-link clicks. The key is
  // public in the script tag, so a beacon may carry it in the URL.
  var RECS_PATH = "/events/recommendations";
  var canReport = !!(window.navigator && typeof window.navigator.sendBeacon === "function");

  function report(events) {
    if (!canReport || !events.length) return;
    try {
      window.navigator.sendBeacon(
        host + RECS_PATH + "?key=" + encodeURIComponent(store),
        JSON.stringify(events)
      );
    } catch (e) {
      /* never break the store's page */
    }
  }

  function recsEvent(type, itemid, rank, contextItemid) {
    var event = {
      timestamp: Date.now(), visitorid: visitorId(), type: type,
      itemid: itemid, rank: rank,
    };
    if (contextItemid !== null) event.context_itemid = contextItemid;
    return event;
  }

  // Take over the store's stub and send what it queued.
  var queued = (window.Motive && window.Motive.queue) || [];
  window.Motive = { track: track, version: "1" };
  for (var q = 0; q < queued.length; q++) track(queued[q][0], queued[q][1]);

  // ---------------------------------------------------------------
  // Recommendations
  // ---------------------------------------------------------------

  var STYLE =
    "#motive-recommendations .motive-recs{margin:2.5rem 0 0;font:inherit;color:inherit}" +
    "#motive-recommendations .motive-recs h2{font-size:1.25rem;margin:0 0 1rem}" +
    "#motive-recommendations .motive-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1rem;align-items:start}" +
    "#motive-recommendations .motive-card{display:flex;flex-direction:column;border:1px solid rgba(0,0,0,.1);border-radius:12px;overflow:hidden;background:#fff;color:inherit}" +
    "#motive-recommendations .motive-card:hover{box-shadow:0 4px 16px rgba(0,0,0,.06)}" +
    "#motive-recommendations .motive-link{color:inherit;text-decoration:none;display:block;flex:1}" +
    "#motive-recommendations .motive-card img{width:100%;aspect-ratio:1;object-fit:cover;display:block}" +
    "#motive-recommendations .motive-body{padding:.7rem .85rem .85rem;display:flex;flex-direction:column;gap:.25rem}" +
    "#motive-recommendations .motive-name{font-weight:500}" +
    "#motive-recommendations .motive-price{opacity:.7}" +
    "#motive-recommendations .motive-reason{font-size:.85rem;opacity:.75;line-height:1.35}" +
    "#motive-recommendations .motive-intents{display:flex;flex-wrap:wrap;gap:.5rem;margin:0 0 .75rem}" +
    "#motive-recommendations .motive-intent{font:inherit;font-size:.9rem;padding:.4rem .9rem;border-radius:999px;border:1px solid rgba(0,0,0,.15);background:#fff;color:inherit;cursor:pointer}" +
    "#motive-recommendations .motive-intent[aria-pressed=true]{background:#222;color:#fff;border-color:#222}" +
    "#motive-recommendations .motive-intent-note{font-size:.85rem;opacity:.7;margin:0 0 1rem}" +
    "#motive-recommendations .motive-recs[aria-busy=true] .motive-grid{opacity:.5}" +
    "#motive-recommendations .motive-why{border-top:1px solid rgba(0,0,0,.1);padding:.55rem .85rem .7rem;font-size:.82rem;line-height:1.4}" +
    "#motive-recommendations .motive-why summary{cursor:pointer;color:#36594c;font-weight:600}" +
    "#motive-recommendations .motive-why ul{padding-left:1.1rem;margin:.5rem 0 0}" +
    "#motive-recommendations .motive-why li+li{margin-top:.35rem}" +
    "@media(max-width:850px){#motive-recommendations .motive-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}" +
    "@media(max-width:480px){#motive-recommendations .motive-grid{grid-template-columns:minmax(0,1fr)}}";

  function addStyle() {
    if (document.getElementById("motive-style")) return;
    var style = document.createElement("style");
    style.id = "motive-style";
    style.textContent = STYLE;
    document.head.appendChild(style);
  }

  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function price(value) {
    try {
      return new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" }).format(value);
    } catch (e) {
      return "$" + Number(value).toFixed(2);
    }
  }

  function onCardClick(itemid, rank, contextItemid) {
    return function (event) {
      if (event.target && event.target.closest && event.target.closest(".motive-why")) return;
      report([recsEvent("click", itemid, rank, contextItemid)]);
    };
  }

  function intentButtons(placeholder, data, contextItemid) {
    var row = element("div", "motive-intents");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "Steer these recommendations");
    for (var i = 0; i < INTENTS.length; i++) {
      var preset = INTENTS[i];
      var button = element("button", "motive-intent", preset.label);
      button.type = "button";
      button.setAttribute("data-motive-intent", preset.id);
      button.setAttribute("aria-pressed", String(data.intent === preset.id));
      // Pressing the active button again goes back to the shopper's usual picks.
      button.addEventListener("click", (function (id) {
        return function () {
          fill(placeholder, data.intent === id ? null : id);
        };
      })(preset.id));
      row.appendChild(button);
    }
    return row;
  }

  function intentNote(intent) {
    for (var i = 0; i < INTENTS.length; i++) {
      if (INTENTS[i].id === intent) return INTENTS[i].note + INTENT_FOOTNOTE;
    }
    return null;
  }

  function render(placeholder, data, contextItemid) {
    var cards = [];
    var shown = [];
    for (var i = 0; i < data.recommendations.length; i++) {
      var rec = data.recommendations[i];
      var product = data.products && data.products[String(rec.itemid)];
      if (!product || !rec.explanation) continue;

      var card = element("div", "motive-card");
      card.setAttribute("data-motive-rec-itemid", String(rec.itemid));
      var link = element(product.url ? "a" : "div", "motive-link");
      if (product.url) link.href = product.url;

      var recItem = asId(rec.itemid);
      var rank = asId(rec.rank) || i + 1;
      if (canReport && recItem !== null) {
        card.addEventListener("click", onCardClick(recItem, rank, contextItemid));
        shown.push([recItem, rank]);
      }

      var image = element("img");
      image.src = product.image;
      image.alt = product.name;
      image.loading = "lazy";
      link.appendChild(image);

      var body = element("div", "motive-body");
      body.appendChild(element("span", "motive-name", product.name));
      body.appendChild(element("span", "motive-price", price(product.price)));
      body.appendChild(element("span", "motive-reason", rec.explanation));
      link.appendChild(body);
      card.appendChild(link);
      if (product.details && product.details.length) {
        var why = element("details", "motive-why");
        why.appendChild(element("summary", null, "Why this?"));
        var list = element("ul");
        for (var d = 0; d < product.details.length; d++) {
          list.appendChild(element("li", null, product.details[d]));
        }
        why.appendChild(list);
        card.appendChild(why);
      }
      cards.push(card);
    }
    if (!cards.length) return; // nothing to show: leave the page as it was

    var section = element("section", "motive-recs");
    section.appendChild(
      element(
        "h2",
        null,
        data.context === "product" || (data.context == null && contextItemid !== null)
          ? data.segment === "new_user" ? "Similar to this product" : "For you and this product"
          : data.segment === "new_user" ? "Popular at this store" : "Recommended for you"
      )
    );
    // Intents steer a shopper's own history-based picks, so new shoppers and
    // product pages don't get the buttons.
    if (placeholder.getAttribute(INTENTS_ATTRIBUTE) !== null &&
        data.context !== "product" && data.segment !== "new_user") {
      section.appendChild(intentButtons(placeholder, data, contextItemid));
      var note = intentNote(data.intent);
      if (note) section.appendChild(element("p", "motive-intent-note", note));
    }
    var grid = element("div", "motive-grid");
    for (var c = 0; c < cards.length; c++) grid.appendChild(cards[c]);
    section.appendChild(grid);

    addStyle();
    var current = placeholder.childNodes.length ? placeholder.childNodes[0] : null;
    if (current) placeholder.replaceChild(section, current);
    else placeholder.appendChild(section);

    var impressions = [];
    for (var s = 0; s < shown.length; s++) {
      impressions.push(recsEvent("impression", shown[s][0], shown[s][1], contextItemid));
    }
    report(impressions);
  }

  // intent is null on the first fill; a shopper's button press refills the
  // placeholder with that preset (or without one, to go back).
  var latestFill = 0;

  function fill(placeholder, intent) {
    var refresh = intent !== undefined;
    var mine = ++latestFill;
    var itemid = asId(placeholder.getAttribute(ITEM_ATTRIBUTE));
    if (itemid !== null && !refresh) send("view", itemid);

    var count = asId(placeholder.getAttribute(COUNT_ATTRIBUTE));
    count = count === null || count < 1 ? RECOMMENDATIONS : Math.min(count, MAX_RECOMMENDATIONS);

    var url =
      host + "/snippet/recommendations?visitorid=" + visitorId() + "&k=" + count +
      (itemid !== null ? "&itemid=" + itemid : "") +
      (intent ? "&intent=" + encodeURIComponent(intent) : "");

    var shown = refresh && placeholder.childNodes.length ? placeholder.childNodes[0] : null;
    if (shown) shown.setAttribute("aria-busy", "true");

    fetch(url, { headers: { "X-Motive-Key": store } })
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (data) {
        // The shopper may have moved on, or the store may have filled it.
        if (!placeholder.isConnected) return;
        if (!refresh && placeholder.childNodes.length) return;
        if (refresh && mine !== latestFill) return; // a newer press is on its way
        render(placeholder, data, itemid);
        if (shown && placeholder.childNodes[0] === shown) shown.setAttribute("aria-busy", "false");
      })
      .catch(function () {
        /* backend unavailable: the page stays as the store built it */
        if (shown) shown.setAttribute("aria-busy", "false");
      });
  }

  // Single-page stores swap placeholders without reloading, so watch for new ones.
  var seen = typeof WeakSet === "function" ? new WeakSet() : null;

  function scan() {
    var placeholder = document.getElementById(PLACEHOLDER_ID);
    if (!placeholder || (seen && seen.has(placeholder))) return;
    if (seen) seen.add(placeholder);
    fill(placeholder);
  }

  function start() {
    scan();
    if (window.MutationObserver && document.body) {
      new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
