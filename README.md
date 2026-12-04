# Motive

**Explained product recommendations and product analytics for small online stores.**

A store adds one script tag to its pages. Shoppers then see recommendations, each with a one-line reason built from recorded evidence. The store owner signs in to a separate dashboard that shows how each product performs, what to change, and how often recommendations are shown and clicked.

Team Motive (CSE 115A): Krrish Mujoo (Product Owner), Devansh Patil (Scrum Master), Aditya Bashyam, Jaisree David Ravikumar, Rohan Jayaprakash.

---

## Contents

- [Live Demo](#live-demo)
- [Installation](#installation)
- [Dependencies](#dependencies)
- [User Guide](#user-guide)
- [Design](#design)
- [Tests](#tests)
- [Hosting](#hosting)
- [Project Documents](#project-documents)

---

## Live Demo

| Service | URL |
| --- | --- |
| API | https://motive-api-9awe.onrender.com |
| Mock store | https://motive-store.onrender.com |
| Owner dashboard | https://motive-dashboard.onrender.com |

The services run on Render's free plan and sleep after about 15 idle minutes. Open `/health` on the API a minute before a demo.

The full demo flow is in [`docs/DEMO.md`](docs/DEMO.md). It also runs as a script that fails loudly if any step breaks:

```bash
python -m scripts.release_demo                                         # in-process
python -m scripts.release_demo --api https://motive-api-9awe.onrender.com --key mk_...
```

---

## Installation

### Prerequisites

- Python 3.12
- Node.js 18 or later, with npm
- Git LFS, for the model files in `artifacts/`

### 1. Get the code and model files

```bash
git clone https://github.com/patilDevansh/TheFinalMotive.git
cd TheFinalMotive
git lfs pull
```

### 2. Start the backend

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn api.main:app --reload        # http://127.0.0.1:8000
```

The mock store's model files are already in `artifacts/stores/mock/`. To rebuild them from the store's data, run `python -m scripts.build_artifacts --store mock --with-reranker`.

### 3. Start the front ends

Each runs in its own terminal:

```bash
cd store && npm ci && npm run dev          # mock store,        http://localhost:5174
cd dashboard && npm ci && npm run dev      # owner dashboard,   http://localhost:5175
cd frontend && npm ci && npm run dev       # Retailrocket shopper page, http://localhost:5173
```

### Settings

| Variable | Default | Purpose |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | unset | Claude request parsing on the shopper page; without it, the rule-based parser answers |
| `MOTIVE_STORE_KEYS_FILE` | `data/store_keys.json` | Issued store keys, stored as hashes only |
| `MOTIVE_ALLOWED_ORIGINS` | unset | Extra browser origins allowed to call the API |
| `MOTIVE_STORE` | `retailrocket` | Which store the pipeline scripts build for |
| `MOTIVE_HOST` (store) | `http://127.0.0.1:8000` | Where the mock store loads `snippet.js` from |
| `MOTIVE_STORE_KEY` (store) | `mock` | The mock store's key |
| `MOTIVE_API_URL` (dashboard) | `http://127.0.0.1:8000` | Where the dashboard finds the API |

**Store keys.** While no keys file exists, a store's name works as its key, so `mock` works with no setup. Once a keys file exists, only issued keys work:

```bash
python -m scripts.issue_store_key --store mock      # prints an mk_… key once
```

---

## Dependencies

**Python** (`requirements.txt`):

| Package | Version | Used for |
| --- | --- | --- |
| fastapi | 0.141.1 | The API |
| uvicorn | 0.53.0 | Serving the API |
| pydantic | 2.13.5 | Request and event validation |
| numpy | 2.5.2 | Similarity and co-view matrices |
| scipy | 1.18.1 | Sparse matrices |
| pandas | 3.0.5 | Events, analytics and evaluation |
| pyarrow | latest | Fast data files for pandas |
| scikit-learn | 1.9.0 | The tree ranking model |
| anthropic | 1.8.0 | Claude request parsing |
| httpx | 0.28.1 | API test client |
| pytest | 9.1.1 | Tests |

**JavaScript** (`store/`, `dashboard/`, `frontend/`): React 18 and React DOM 18, built with Vite 5 and `@vitejs/plugin-react`. The snippet (`snippet/snippet.js`) is plain JavaScript with no dependencies.

---

## User Guide

### For shoppers: the mock store

1. Open the mock store. Browse by department, search, or open a product.
2. To shop as a returning customer, click **Sign in** and pick a demo shopper (Demo shopper A to H). Without signing in, you browse as a guest.
3. Each product page shows Motive's picks, each with a one-line reason, such as "Often viewed with Rustic Toothbrush Holder 58". A guest or new shopper sees popular items: "Popular with shoppers at this store".
4. On the home page, a signed-in shopper can steer their picks with **Surprise me**, **Go niche**, **Keep it familiar** or **Most popular**. Press the active button again to go back.
5. Add products to the cart and check out. Views, add-to-carts and purchases go to Motive through the snippet.

### For store owners: the dashboard

1. Open the dashboard, enter the store key (`mock` in development) and press **Sign in**.
2. The overview shows the store's headline numbers and:
   - **Products:** views, add-to-carts, purchases and conversion rates, sortable and filterable by date.
   - **Rising and falling:** products that changed most week over week.
   - **Recommendation performance:** impressions, clicks and click-through rate.
3. Click a product to open its page: its funnel, rating trend, recent reviews, suggestions on what to change, and common complaints from low-star reviews.

### For a store adding Motive

Add the script and a placeholder to each page, as set out in [`docs/SNIPPET_CONTRACT.md`](docs/SNIPPET_CONTRACT.md):

```html
<script src="{MOTIVE_HOST}/snippet.js" data-motive-store="{STORE_KEY}" async></script>
<div id="motive-recommendations" data-motive-itemid="461686"></div>
```

```js
window.Motive.track("addtocart", itemid);   // or "transaction"
```

A logged-in shopper's ID goes in `data-motive-visitorid` on `<body>`; guests get a cookie ID. Add `data-motive-intents` to the placeholder to show the intent buttons.

### For the Retailrocket shopper page

Open the shopper page, enter a shopper ID, and type a request such as "something different this time". Each result card opens its evidence: the history item it came from, its scores and its rank before and after the request. Parts of a request the data can't check, such as a brand or price, are listed separately.

---

## Design

### Architecture

```
  Mock store (React)                          Owner dashboard (React)
  product pages, cart, checkout               sign in with store key
        │                                               │
        │  <script src=".../snippet.js">                │  /analytics/*, /stores/*
        ▼                                               │
  Snippet (snippet.js)                                  │
  reads shopper + product IDs, sends events,            │
  fills the placeholder with picks and reasons          │
        │  X-Motive-Key                                 │
        ▼                                               ▼
  ┌─────────────────────────── Motive API (FastAPI) ───────────────────────────┐
  │  /snippet/recommendations   /events   /events/recommendations   /analytics │
  │  store keys · per-store data                                               │
  └───────┬─────────────────────────────────┬──────────────────────────────────┘
          ▼                                 ▼
  Recommendation pipeline              Store data (data/<store>/)
  routing → candidates → ranking       products, events, ratings, reviews,
  → request blend → evidence + reason  received events
          ▲                                 │
          └──── scripts.rebuild ◄───────────┘
```

| Component | Technology | Role |
| --- | --- | --- |
| Mock store | React, Vite | A shop that loads Motive only through the snippet |
| Snippet | JavaScript | Reads shopper and product IDs, sends events, shows picks and reasons |
| Motive API | FastAPI, Uvicorn | Picks, events, analytics, store keys |
| Shopper routing | Python | New (no history), low-history (1–2 items) or established (3+) |
| Candidates | NumPy, SciPy | Similar and co-viewed items, each with the history item it came from |
| Ranking | scikit-learn tree model | Orders candidates by how likely the shopper wants them |
| Requests | Claude API, rule-based fallback | Turns a request into structured fields; never chooses products |
| Explanations | Python | Recorded evidence, shortened into one-line reasons |
| Analytics and suggestions | Python, pandas | Funnel, trends, ratings, complaints and rule-based suggestions |
| Owner dashboard | React, Vite | The owner's separate site |
| Store data | CSV files | Products, events, ratings and reviews per store |

### Data

| | Retailrocket | Mock store |
| --- | --- | --- |
| What it is | A public dataset of real shopping behaviour (about 2.75M events, 2015) | Data the team generated for a realistic shop |
| Products | Item numbers only | 300 named products with categories, prices and images |
| Used for | Building and evaluating the recommender; the shopper page | The store, snippet, dashboard and release demo |

The mock store reuses Retailrocket's item and shopper IDs, so the same pipeline runs on both. [`src/config.py`](src/config.py) holds each store's inputs and split dates; `--store` or `MOTIVE_STORE` picks one.

### Recommendation pipeline

1. **Routing:** each shopper is counted as new, low-history or established.
2. **Candidates:** similar items come from a normalized item-by-feature matrix; co-viewed items come from sessions, where 30 idle minutes ends a session. Items already seen are removed.
3. **Ranking:** a tree model, trained on a time-based split, scores each candidate by similarity, co-views, popularity and history size.
4. **Request blend:** an optional request or intent button adjusts the learned score.
5. **Evidence and reason:** each pick records where it came from and its scores, shown as a one-line reason.

### API

Every store route needs the `X-Motive-Key` header; the snippet sends it automatically. Interactive docs are at `/docs` on a running API.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/snippet.js` | The store snippet |
| GET | `/snippet/recommendations?visitorid=&itemid=&k=&intent=` | Picks and reasons for a page |
| POST | `/events` | Store a view, add-to-cart or purchase |
| POST | `/events/recommendations` | Record recommendation impressions and clicks |
| GET | `/stores/current` | The store a key belongs to |
| GET | `/analytics/products/funnel` | Funnel and conversion rates per product |
| GET | `/analytics/products/{itemid}/funnel` | One product's funnel |
| GET | `/analytics/products/trends` | Rising and falling products |
| GET | `/analytics/products/catalog` | Product names and categories |
| GET | `/analytics/ratings` | Ratings for every product |
| GET | `/analytics/products/{itemid}/ratings` | One product's ratings |
| GET | `/analytics/products/{itemid}/rating-trend` | One product's rating over time |
| GET | `/analytics/products/{itemid}/reviews` | One product's recent reviews |
| GET | `/analytics/products/{itemid}/suggestions` | What to change, with the numbers behind it |
| GET | `/analytics/products/{itemid}/complaints` | Common complaints from low-star reviews |
| GET | `/analytics/recommendations/performance` | Impressions, clicks and click-through rate |
| POST | `/recommend/intelligent` | Retailrocket picks for a typed request (shopper page) |

### Project structure

```
api/          FastAPI app and routes
src/          pipeline, evidence, reasons, intent parsing (src/llm/), analytics, store keys
scripts/      artifact build, training, rebuild, evaluation, regression suite, release demo
snippet/      snippet.js, the store-side script
store/        the mock store (React, Vite)
dashboard/    the owner dashboard (React, Vite)
frontend/     the Retailrocket shopper page (React, Vite)
data/mock/    mock catalog, events, ratings, reviews, demo shoppers
artifacts/    model files (Git LFS); artifacts/stores/mock/ for the mock store
docs/         snippet contract, hosting, rebuild, demo, evaluation, spikes, task specs, Scrum documents
tests/        pytest suites
```

Further design documents: [`docs/SNIPPET_CONTRACT.md`](docs/SNIPPET_CONTRACT.md), [`docs/HOSTING.md`](docs/HOSTING.md), [`docs/REBUILD.md`](docs/REBUILD.md), the spikes in [`docs/spikes/`](docs/spikes/) and each task's spec in [`docs/tasks/`](docs/tasks/).

---

## Tests

One command rebuilds the mock store's model files, retrains the ranking model, and runs pytest and the regression suite. It stops at the first failed step:

```bash
python -m scripts.rebuild
```

| Suite | Command |
| --- | --- |
| Python tests (`tests/`) | `pytest -q` |
| Regression suite | `python -m scripts.regression_suite` |
| Dashboard tests (`dashboard/tests/`) | `cd dashboard && npm test` |
| Release demo | `python -m scripts.release_demo` |

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs `python -m scripts.rebuild` on every pull request and every push to `main`. Tests that load the Retailrocket model need the real files from `git lfs pull`.

---

## Hosting

[`render.yaml`](render.yaml) defines the API, the mock store and the dashboard as three Render services. Deployment, secrets and key rotation are in [`docs/HOSTING.md`](docs/HOSTING.md).

---

## Project Documents

The Scrum documents, test plan and release summary are in [`docs/scrum/`](docs/scrum/):

| Document | File |
| --- | --- |
| Release plan | `Motive-Release-Plan.pdf` |
| Sprint plans | `Motive-Sprint-1-Plan.pdf` to `Motive-Sprint-4-Plan.pdf` |
| Sprint reports | `Motive-Sprint-1-Report.pdf` to `Motive-Sprint-4-Report.pdf` |
| Team working agreements, Definitions of Done and style guides | `Motive-Team-Working-Agreements.pdf` |
| Scrum board | `Motive-Scrum-Board.xlsx` |
| Test plan and report | `Motive-Test-Plan-and-Report.pdf` |
| Release summary: key user stories, known problems and product backlog | `Motive-Release-Summary.pdf` |
