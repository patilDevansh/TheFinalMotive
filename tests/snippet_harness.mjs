// Runs snippet/snippet.js against a fake page for tests/test_S3_01.py.
//
//   node tests/snippet_harness.mjs <snippet.js> '<scenario JSON>'
//
// Scenario: { bodyVisitorId, cookie, placeholderItemId (null = no placeholder,
// undefined or "" = placeholder without item), placeholderCount,
// placeholderIntents (set = data-motive-intents present), queue, response,
// responses ({intent or "": response}, used before response), responseOk,
// after, press (intent buttons to click, in order) }
// Prints JSON: { fetches, cookie, motiveKeys, placeholder }.

import { readFileSync } from "node:fs";
import vm from "node:vm";

const [snippetPath, scenarioJson] = process.argv.slice(2);
const scenario = JSON.parse(scenarioJson);

class El {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.attrs = {};
    this.children = [];
    this.className = "";
    this.textContent = null;
    this.parentNode = null;
  }
  setAttribute(name, value) { this.attrs[name] = String(value); }
  getAttribute(name) { return name in this.attrs ? this.attrs[name] : null; }
  appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
  replaceChild(next, old) {
    const i = this.children.indexOf(old);
    next.parentNode = this;
    this.children[i] = next;
    return old;
  }
  addEventListener(type, fn) { (this.listeners ||= {})[type] = fn; }
  get childNodes() { return this.children; }
  get isConnected() { return true; }
  set href(v) { this.attrs.href = v; }
  set src(v) { this.attrs.src = v; }
  set alt(v) { this.attrs.alt = v; }
  set loading(v) { this.attrs.loading = v; }
  set id(v) { this.attrs.id = v; }
  get id() { return this.attrs.id; }
  toJSON() {
    return {
      tag: this.tagName.toLowerCase(),
      className: this.className || undefined,
      text: this.textContent ?? undefined,
      attrs: Object.keys(this.attrs).length ? this.attrs : undefined,
      children: this.children.length ? this.children : undefined,
    };
  }
}

const cookies = new Map();
if (scenario.cookie) {
  const [name, value] = scenario.cookie.split("=");
  cookies.set(name, value);
}

const body = new El("body");
if (scenario.bodyVisitorId != null) body.setAttribute("data-motive-visitorid", scenario.bodyVisitorId);
const head = new El("head");

let placeholder = null;
if (scenario.placeholderItemId !== null) {
  placeholder = new El("div");
  placeholder.setAttribute("id", "motive-recommendations");
  if (scenario.placeholderItemId !== undefined && scenario.placeholderItemId !== "") {
    placeholder.setAttribute("data-motive-itemid", scenario.placeholderItemId);
  }
  if (scenario.placeholderIntents !== undefined) {
    placeholder.setAttribute("data-motive-intents", scenario.placeholderIntents);
  }
  if (scenario.placeholderCount !== undefined) {
    placeholder.setAttribute("data-motive-count", scenario.placeholderCount);
  }
}

const script = {
  src: "http://motive.test/snippet.js",
  getAttribute: (name) => (name === "data-motive-store" ? "mock" : null),
};

const document = {
  readyState: "complete",
  body,
  head,
  currentScript: script,
  get cookie() { return [...cookies].map(([k, v]) => `${k}=${v}`).join("; "); },
  set cookie(text) {
    const [pair] = text.split(";");
    const eq = pair.indexOf("=");
    cookies.set(pair.slice(0, eq).trim(), pair.slice(eq + 1).trim());
  },
  createElement: (tag) => new El(tag),
  getElementById: (id) => {
    if (id === "motive-recommendations") return placeholder;
    if (id === "motive-style") return head.children.find((c) => c.id === "motive-style") || null;
    return null;
  },
  querySelector: () => null,
  addEventListener: () => {},
};

const fetches = [];
function fakeFetch(url, options = {}) {
  fetches.push({
    url,
    method: options.method || "GET",
    key: (options.headers || {})["X-Motive-Key"],
    body: options.body ? JSON.parse(options.body) : undefined,
  });
  if (url.includes("/snippet/recommendations")) {
    if (scenario.responseOk === false) {
      return Promise.resolve({ ok: false, status: 500, json: () => Promise.resolve({}) });
    }
    const intent = new URL(url).searchParams.get("intent") || "";
    const response = scenario.responses && intent in scenario.responses
      ? scenario.responses[intent] : scenario.response;
    return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(response) });
  }
  return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) });
}

const window = {
  location: { href: "http://shop.test/#/p/1" },
  crypto: globalThis.crypto,
  Motive: scenario.queue ? { queue: scenario.queue, track() {} } : undefined,
};

const context = vm.createContext({
  window, document, fetch: fakeFetch, URL, Intl, Uint32Array, WeakSet, JSON, Number, String,
  console,
});
context.window = Object.assign(window, { document });

vm.runInContext(readFileSync(snippetPath, "utf8"), context);

// Calls the store makes after the snippet has loaded.
for (const [event, itemid] of scenario.after || []) window.Motive.track(event, itemid);

await new Promise((resolve) => setTimeout(resolve, 20));

function findButton(node, intent) {
  if (!node) return null;
  if (node.attrs && node.attrs["data-motive-intent"] === intent) return node;
  for (const child of node.children || []) {
    const found = findButton(child, intent);
    if (found) return found;
  }
  return null;
}

for (const intent of scenario.press || []) {
  const button = findButton(placeholder, intent);
  if (!button) throw new Error(`no ${intent} button`);
  button.listeners.click();
  await new Promise((resolve) => setTimeout(resolve, 20));
}

console.log(JSON.stringify({
  fetches,
  cookie: document.cookie,
  motiveKeys: window.Motive ? Object.keys(window.Motive) : [],
  placeholder,
}));
