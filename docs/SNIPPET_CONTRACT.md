# Snippet contract

How a store talks to Motive. The mock store (Sprint 2), the snippet and
`POST /events` build against this contract, and a real store would use it
the same way. The parts code can check are pinned in
`src/snippet_contract.py` and tested in `tests/test_S1_07.py`.

## 1. Snippet as the only link

A store adds exactly two things to its pages.

The script tag, once per page:

```html
<script src="{MOTIVE_HOST}/snippet.js" data-motive-store="{STORE_KEY}" async></script>
```

An empty placeholder where recommendations should appear:

```html
<div id="motive-recommendations"></div>
```

Add-to-cart and purchase call one snippet function:

```js
window.Motive.track(event, itemid)
```

where `event` is `"addtocart"` or `"transaction"`. The snippet sends page
views itself.

The store's own code never calls the backend. Every request to Motive goes
through the snippet, so a store can't send events in a different format or
skip the shopper ID.

### Product context

A product page puts its item ID on the placeholder:

```html
<div id="motive-recommendations" data-motive-itemid="461686"></div>
```

The placeholder stays otherwise empty; the snippet fills it.

### Shopper context and count

Any other page (a home page, a cart) leaves out `data-motive-itemid`, and the
snippet shows the shopper's own recommendations: their history-based picks
from the ML pipeline, or popular items for a new shopper. `data-motive-count`
asks for 1 to 12 recommendations (default 4):

```html
<div id="motive-recommendations" data-motive-count="12"></div>
```

### Shopper intent buttons

A placeholder with `data-motive-intents` (any value) also gets four buttons
that let a shopper steer their own recommendations:

```html
<div id="motive-recommendations" data-motive-count="12" data-motive-intents></div>
```

| Button | `intent` | Supported field it sets (`src/intent.py`) |
| --- | --- | --- |
| Surprise me | `surprise` | `exploration_preference = "exploratory"` |
| Go niche | `niche` | `popularity_preference = "niche"` |
| Keep it familiar | `familiar` | `exploration_preference = "familiar"` |
| Most popular | `popular` | `popularity_preference = "popular"` |

A press refills the placeholder from
`/snippet/recommendations?...&intent=<preset>`; pressing the active button
again goes back to the usual picks. Presets map straight to the field, so no
language model is called. The learned ranking keeps 85% of the score, so the
picks shift rather than start over, and the snippet says so under the
buttons. The buttons only appear on a shopper's own recommendations: not on
product pages, and not for a new shopper, who gets popular items that intent
doesn't change. `INTENT_PRESETS` in `src/snippet_contract.py` pins the names.

## 2. Shopper ID

| Shopper | Where the ID comes from |
| --- | --- |
| Logged in | `data-motive-visitorid` on `<body>`, set by the store |
| Guest, seen before | the `motive_vid` cookie |
| Guest, first visit | a new guest ID, which the snippet stores in `motive_vid` |

Rules:

- The page attribute wins over the cookie.
- IDs are non-negative integers. A value that isn't one is ignored.
- Guest IDs are integers from 10,000,000 up, above every Retailrocket visitor
  ID, so a guest is never mistaken for a shopper the pipeline was trained on.
  A cookie value below 10,000,000 is ignored and replaced.
- Logged-in shoppers in the mock store use the same Retailrocket visitor IDs
  the pipeline trains on.

`resolve_visitorid()` is the reference version of these rules; the snippet
does the same in JavaScript.

## 3. Standard events

Every view, add-to-cart and purchase is one JSON object:

```json
{
  "timestamp": 1442004589439,
  "visitorid": 257597,
  "event": "view",
  "itemid": 355908
}
```

| Field | Type | Rule |
| --- | --- | --- |
| `timestamp` | integer | milliseconds since the Unix epoch |
| `visitorid` | integer | the shopper ID from section 2 |
| `event` | string | `view`, `addtocart` or `transaction` |
| `itemid` | integer | a Retailrocket item ID in the store's catalog |
| `transactionid` | integer, optional | only on `transaction` events |

These are the column names and event values of the event data the pipeline
already reads (`timestamp,visitorid,event,itemid,transactionid`), so live
events and the mock data read the same. An event with a missing field, an
extra field, another event name, a non-integer ID, a timestamp in seconds, or
a `transactionid` on a non-transaction event is rejected (`parse_event()`
raises `ValueError`; `POST /events` will answer 400).

The mock data from Store-data must use these same columns. If they change,
they change here and in the mock data together.

## 4. Recommendation response

The snippet receives:

```json
{
  "visitorid": 257597,
  "segment": "established",
  "recommendations": [
    {
      "itemid": 355908,
      "rank": 1,
      "explanation": "Item 355908 is most similar to item 461686 from your history with a catalog-property similarity of 0.82."
    }
  ]
}
```

- `rank` starts at 1 and follows Motive's ranking.
- `explanation` is the text the explanation generator built from the
  evidence recorded for that item. An item without one is left out; the
  snippet never shows generic text.
- The store-specific endpoint sets `context` to `"product"` for a valid
  `data-motive-itemid`, or `"shopper"` otherwise. For known shoppers, a
  product page ranks candidates with the trained shopper-and-product model.
  For guests, it uses catalog-similar products. The displayed item is excluded.
- `products` (added in S3-01) maps each recommended `itemid` to the card the
  snippet draws: `name`, `category`, `price`, `image` and `url`, taken only
  from the store's own catalog. Motive never claims a brand, price or use
  case the catalog can't verify.
- `intent` (added in S4) is the preset applied to the shopper's own
  recommendations (`surprise`, `niche`, `familiar` or `popular`), or `null`
  when none was asked for or the shopper is new.

`build_snippet_response()` builds this from the response that
`POST /recommend/intelligent` returns today.

The store-specific `GET /snippet/recommendations` endpoint also returns a
`products` map keyed by item ID. Each product entry supplies the card's name,
category, price, image, link, and an optional `details` list for the card's
"Why this?" disclosure. This card data does not change the ranked
`SnippetResponse` contract above. Product-page headings come from the page's
`data-motive-itemid` attribute. Details name observed shopper actions,
co-views, matching mock product types, and a positive measured change in the
model score when present. The mock catalog has names and categories, while its
feature tokens and new category tree have no named materials, colors, sizes,
or other traits. Explanations do not infer those traits from opaque tokens.
The disclosure also includes the product's accepted average rating, rating
count, and latest written review when available. These are customer feedback
about the item, not inputs to the recommendation ranking.

## 5. Fallbacks

- A shopper with no history gets popular items, ranked and explained the
  same way.
- If Motive can't be reached or returns an error, the snippet leaves the
  placeholder empty and the page works as before.

## 6. Store keys (Stores-and-hosting)

Every request the snippet or the dashboard sends carries the store's key in
an `X-Motive-Key` header: `POST /events`, `/snippet/recommendations`, every
`/analytics/...` endpoint and `/stores/current`. The store comes from the key
only; there is no `store` parameter, so a request can only read or write the
data of the store its key belongs to. A missing or unknown key gets `401`.

The key is the value of `data-motive-store` on the script tag. Keys are
issued with `python -m scripts.issue_store_key --store <store>`; only their
hashes are kept, in the gitignored `data/store_keys.json`. In development,
while no keys file exists, a store's name (`mock`) works as its key.
