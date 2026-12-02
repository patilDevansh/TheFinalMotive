"""Generate the mock store's data (S1-06).

    python -m scripts.generate_mock_store_data

Writes data/mock/:
- products.csv        the catalog: name, category, price, stock, image
- events.csv          views, add-to-carts and purchases (standard event format)
- ratings.csv         1-5 stars, only from shoppers who bought the product
- reviews.csv         text reviews for some of those ratings
- item_properties.csv catalog properties in the Retailrocket format
                      (timestamp, itemid, property, value), which the
                      pipeline rebuild reads
- category_tree.csv   the category hierarchy in the Retailrocket format
                      (categoryid, parentid; empty parentid for a root).
                      Products reference the leaf categories through
                      their categoryid property.
- shoppers.csv        logged-in shopper accounts for the mock store
- personalities.csv   the behaviour each product was generated with
                      (ground truth for checking analytics and suggestions;
                      not part of the store's data)

IDs match the ML pipeline: every product is a Retailrocket item with content
features, and every shopper is a Retailrocket visitor with history. A category
is one popular item plus its most similar items, so products that look alike
to the content model sit in the same category.

Shoppers have tastes. Each category is split into taste groups of similar
products (by the content model). A shopper favours one to three categories,
with their own weighting across them, and in each favourite category prefers
one taste group. Within a session, the next product tends to come from the
same group as the last one. So shoppers in the same category still browse
different products, and items viewed together share a taste: something for
co-visitation and the ranking model to learn beyond "popular in a category".

The output is deterministic for a given seed.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.artifacts import load_artifacts
from src.store_data import (
    check_category_tree,
    load_store_data,
    read_category_tree,
    unmatched_ids,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "mock"

SEED = 42
START = pd.Timestamp("2026-08-03")  # a Monday
END = pd.Timestamp("2026-11-30")    # exclusive; 17 full weeks
N_VISITORS = 1500
N_SHOPPER_ACCOUNTS = 8
ITEMS_PER_CATEGORY = 25

# Shopper taste (see the module docstring).
TASTE_GROUPS_PER_CATEGORY = 5   # groups of ITEMS_PER_CATEGORY / 5 = 5 products
FAVOURITE_SHARE = 0.75          # views in a favourite category (else any category)
TASTE_SHARE = 0.75              # views in a favourite category's preferred group
SESSION_STICKINESS = 0.6        # next view from the same group as the last one

# Category name, product nouns, price range.
CATEGORIES = [
    ("Kitchen", ["Pan", "Kettle", "Knife Set", "Cutting Board", "Mixing Bowl", "Spatula"], (8, 120)),
    ("Home Decor", ["Vase", "Lamp", "Cushion", "Wall Clock", "Candle", "Mirror"], (10, 150)),
    ("Outdoor", ["Tent", "Lantern", "Camp Chair", "Cooler", "Hammock", "Backpack"], (15, 260)),
    ("Electronics", ["Headphones", "Speaker", "Charger", "Power Bank", "Cable", "Webcam"], (9, 300)),
    ("Office", ["Notebook", "Desk Organizer", "Pen Set", "Desk Lamp", "Stapler", "Planner"], (4, 90)),
    ("Fitness", ["Yoga Mat", "Dumbbell", "Jump Rope", "Water Bottle", "Resistance Band", "Foam Roller"], (6, 140)),
    ("Bath", ["Towel", "Bath Mat", "Soap Dish", "Shower Caddy", "Robe", "Toothbrush Holder"], (5, 80)),
    ("Garden", ["Planter", "Watering Can", "Pruner", "Garden Gloves", "Hose", "Seed Kit"], (5, 110)),
    ("Toys", ["Puzzle", "Building Set", "Plush Toy", "Board Game", "Kite", "Toy Car"], (6, 75)),
    ("Bags", ["Tote", "Duffel", "Wallet", "Laptop Sleeve", "Crossbody Bag", "Pouch"], (12, 180)),
    ("Bedding", ["Pillow", "Duvet", "Sheet Set", "Blanket", "Mattress Topper", "Throw"], (15, 220)),
    ("Pet", ["Pet Bed", "Leash", "Bowl", "Chew Toy", "Grooming Brush", "Carrier"], (5, 120)),
]
ADJECTIVES = [
    "Classic", "Compact", "Everyday", "Deluxe", "Essential", "Modern", "Rustic",
    "Lightweight", "Premium", "Simple", "Sturdy", "Soft", "Bold", "Bright",
]

# Behaviour each product is generated with.
#   view_weight: how often it's viewed; cart: view -> add-to-cart chance;
#   buy: add-to-cart -> purchase chance; stars: mean rating.
PERSONALITIES = {
    "popular":           dict(share=0.10, view_weight=6.0, cart=0.12, buy=0.55, stars=4.3),
    "niche":             dict(share=0.15, view_weight=0.4, cart=0.28, buy=0.70, stars=4.5),
    "high_view_low_buy": dict(share=0.10, view_weight=4.0, cart=0.03, buy=0.15, stars=2.8),
    "rising":            dict(share=0.05, view_weight=1.5, cart=0.10, buy=0.50, stars=4.4),
    "falling":           dict(share=0.05, view_weight=1.5, cart=0.10, buy=0.40, stars=3.0),
    "regular":           dict(share=0.55, view_weight=1.0, cart=0.10, buy=0.45, stars=None),
}

REVIEW_TEXT = {
    1: ["Not what I hoped for.", "Stopped working quickly.", "Would not buy again."],
    2: ["Below expectations.", "Okay at first, then disappointing.", "Quality could be better."],
    3: ["Does the job.", "Average, nothing special.", "Fine for the price I paid."],
    4: ["Works well.", "Happy with this one.", "Good quality, would recommend."],
    5: ["Excellent, exactly what I needed.", "Love it.", "Great quality, buying another."],
}


def ms(ts: pd.Timestamp) -> int:
    return int(ts.value // 1_000_000)


def build_catalog(rng, artifacts):
    matrix = artifacts["normalized_item_matrix"].tocsr()
    item_ids = artifacts["item_ids"]
    item_to_index = artifacts["item_to_index"]
    popularity = artifacts["weighted_popularity"]

    used, anchors, clusters = set(), [], []
    for anchor in popularity.index:
        if len(clusters) == len(CATEGORIES):
            break
        anchor = int(anchor)
        index = item_to_index.get(anchor)
        if index is None or anchor in used:
            continue
        row = matrix[index]
        if row.nnz == 0:
            continue
        # Keep categories apart: skip anchors similar to an earlier one.
        if anchors and (matrix[anchors] @ row.T).toarray().max() > 0.5:
            continue
        sims = (row @ matrix.T).toarray().ravel()
        sims[index] = -1
        # Highest similarity first; equal similarities in item ID order, so
        # every machine picks the same items (argsort/argpartition don't fix
        # the order of ties).
        positive = np.flatnonzero(sims > 0)
        rounded = np.round(sims[positive], 12)
        top = positive[np.lexsort((item_ids[positive], -rounded))][:200]
        members = [anchor]
        for j in top:
            candidate = int(item_ids[j])
            if sims[j] <= 0 or candidate in used or candidate in members:
                continue
            members.append(candidate)
            if len(members) == ITEMS_PER_CATEGORY:
                break
        if len(members) < ITEMS_PER_CATEGORY:
            continue
        anchors.append(index)
        used.update(members)
        clusters.append(members)

    products, names = [], set()
    for (category, nouns, (low, high)), members in zip(CATEGORIES, clusters):
        for itemid in members:
            name = f"{rng.choice(ADJECTIVES)} {rng.choice(nouns)}"
            while name in names:
                name = f"{name} {rng.integers(2, 99)}"
            names.add(name)
            products.append({
                "itemid": itemid,
                "name": name,
                "category": category,
                "price": round(float(rng.uniform(low, high)), 2),
                "stock": int(0 if rng.random() < 0.06 else rng.integers(1, 120)),
                "image": f"images/{itemid}.svg",
            })
    return pd.DataFrame(products)


def assign_personalities(rng, products):
    names = list(PERSONALITIES)
    shares = np.array([PERSONALITIES[n]["share"] for n in names])
    assigned = rng.choice(names, size=len(products), p=shares / shares.sum())
    frame = products[["itemid"]].copy()
    frame["personality"] = assigned
    frame["star_mean"] = [
        PERSONALITIES[p]["stars"] or round(float(rng.uniform(3.4, 4.4)), 2)
        for p in assigned
    ]
    return frame


# Parent groups for the category tree, in order; they take the IDs after the
# leaf categories. Every category in CATEGORIES belongs to exactly one.
CATEGORY_GROUPS = [
    ("Home", ["Bath", "Bedding", "Home Decor", "Kitchen"]),
    ("Outdoors and sport", ["Fitness", "Garden", "Outdoor"]),
    ("Everyday carry and work", ["Bags", "Electronics", "Office"]),
    ("Family and pets", ["Pet", "Toys"]),
]


def category_codes(categories) -> dict:
    """Leaf category name -> categoryid: 1, 2, ... in name order."""
    return {c: i + 1 for i, c in enumerate(sorted(set(categories)))}


def category_tree(products) -> pd.DataFrame:
    """The category hierarchy as Retailrocket's category_tree.csv.

    Leaf categories (the ones products use) keep their categoryid and point
    to a parent group; parent groups are roots with an empty parentid.
    """
    leaves = category_codes(products["category"])
    grouped = [c for _, members in CATEGORY_GROUPS for c in members]
    if sorted(grouped) != sorted(leaves):
        raise ValueError("CATEGORY_GROUPS must cover every category exactly once")
    rows = []
    for offset, (_, members) in enumerate(CATEGORY_GROUPS):
        parent = len(leaves) + offset + 1
        rows += [(leaves[c], parent) for c in members]
        rows.append((parent, None))
    tree = pd.DataFrame(rows, columns=["categoryid", "parentid"])
    tree["parentid"] = tree["parentid"].astype("Int64")
    return tree.sort_values("categoryid", kind="stable").reset_index(drop=True)


def item_properties(products, artifacts):
    matrix = artifacts["normalized_item_matrix"].tocsr()
    item_to_index = artifacts["item_to_index"]
    codes = {c: str(i) for c, i in category_codes(products["category"]).items()}
    timestamp = ms(START)
    rows = []
    for product in products.itertuples():
        columns = matrix[item_to_index[product.itemid]].indices
        rows += [
            (timestamp, product.itemid, "categoryid", codes[product.category]),
            (timestamp, product.itemid, "available", "1" if product.stock > 0 else "0"),
            (timestamp, product.itemid, "features", " ".join(f"t{c}" for c in sorted(columns))),
        ]
    return pd.DataFrame(rows, columns=["timestamp", "itemid", "property", "value"])


def taste_groups(products, artifacts) -> dict:
    """{itemid: group} where a group is (category, n) of similar products.

    Within each category, seeds are picked farthest-first (the product least
    similar to the seeds so far, starting from the category's first product),
    and each seed takes its most similar remaining products in turn, so groups
    are equal-sized and deterministic.
    """
    matrix = artifacts["normalized_item_matrix"].tocsr()
    item_to_index = artifacts["item_to_index"]
    groups = {}
    for category, frame in products.groupby("category", sort=True):
        items = [int(i) for i in frame["itemid"]]
        rows = matrix[[item_to_index[i] for i in items]]
        sims = (rows @ rows.T).toarray()
        n_groups = TASTE_GROUPS_PER_CATEGORY
        size = len(items) // n_groups
        seeds = [0]
        while len(seeds) < n_groups:
            closeness = sims[:, seeds].max(axis=1)
            closeness[seeds] = np.inf
            seeds.append(int(np.argmin(closeness)))
        free = set(range(len(items))) - set(seeds)
        members = {g: [seed] for g, seed in enumerate(seeds)}
        while free:
            for g, seed in enumerate(seeds):
                if not free or len(members[g]) >= size + (1 if g < len(items) % n_groups else 0):
                    continue
                best = max(free, key=lambda j: (sims[seed, j], -items[j]))
                members[g].append(best)
                free.discard(best)
        for g, indexes in members.items():
            for j in indexes:
                groups[items[j]] = (category, g)
    return groups


def simulate(rng, products, personalities, artifacts):
    trained_visitors = np.array(sorted(artifacts["user_history_count"]))
    visitors = rng.choice(trained_visitors, size=N_VISITORS, replace=False)

    traits = personalities.set_index("itemid")
    by_category = {
        category: group["itemid"].to_numpy()
        for category, group in products.groupby("category")
    }
    categories = sorted(by_category)
    days = (END - START).days

    def view_weights(items, day):
        progress = day / days
        weights = []
        for itemid in items:
            kind = traits.at[itemid, "personality"]
            weight = PERSONALITIES[kind]["view_weight"]
            if kind == "rising":
                weight *= 0.3 + 2.7 * progress
            elif kind == "falling":
                weight *= 3.0 - 2.7 * progress
            weights.append(weight)
        weights = np.array(weights)
        return weights / weights.sum()

    events, ratings, reviews = [], [], []
    rated = set()
    transaction_id = 1
    end_ms = ms(END)

    groups = taste_groups(products, artifacts)
    group_items = {}
    for itemid, group in groups.items():
        group_items.setdefault(group, []).append(itemid)
    group_items = {g: np.array(sorted(i)) for g, i in group_items.items()}

    for visitorid in visitors:
        visitorid = int(visitorid)
        # Taste: favourite categories with their own weights, and a preferred
        # group of similar products in each.
        n_favourites = int(rng.choice([1, 2, 3], p=[0.3, 0.45, 0.25]))
        favourites = list(rng.choice(categories, size=n_favourites, replace=False))
        favourite_weights = rng.dirichlet(np.full(n_favourites, 2.0))
        preferred = {c: (c, int(rng.integers(0, TASTE_GROUPS_PER_CATEGORY))) for c in favourites}
        for _ in range(1 + rng.poisson(3)):
            day = int(rng.integers(0, days))
            start = START + pd.Timedelta(days=day, hours=int(rng.integers(7, 23)),
                                         minutes=int(rng.integers(0, 60)))
            clock = ms(start)
            cart = []
            last_group = None
            for _ in range(min(12, 1 + rng.poisson(3))):
                if last_group is not None and rng.random() < SESSION_STICKINESS:
                    items = group_items[last_group]
                else:
                    if rng.random() < FAVOURITE_SHARE:
                        category = favourites[int(rng.choice(n_favourites, p=favourite_weights))]
                    else:
                        category = rng.choice(categories)
                    if category in preferred and rng.random() < TASTE_SHARE:
                        items = group_items[preferred[category]]
                    else:
                        items = by_category[category]
                itemid = int(rng.choice(items, p=view_weights(items, day)))
                last_group = groups[itemid]
                clock += int(rng.integers(20_000, 240_000))
                events.append((clock, visitorid, "view", itemid, None))
                kind = traits.at[itemid, "personality"]
                if rng.random() < PERSONALITIES[kind]["cart"] and itemid not in cart:
                    clock += int(rng.integers(10_000, 90_000))
                    events.append((clock, visitorid, "addtocart", itemid, None))
                    cart.append(itemid)
            bought = [i for i in cart
                      if rng.random() < PERSONALITIES[traits.at[i, "personality"]]["buy"]]
            if bought:
                clock += int(rng.integers(60_000, 600_000))
                for itemid in bought:
                    events.append((clock, visitorid, "transaction", itemid, transaction_id))
                transaction_id += 1
            for itemid in bought:
                if (visitorid, itemid) in rated or rng.random() > 0.55:
                    continue
                rated_at = clock + int(rng.integers(2, 11)) * 86_400_000
                if rated_at >= end_ms:
                    continue
                rated.add((visitorid, itemid))
                stars = int(np.clip(round(rng.normal(traits.at[itemid, "star_mean"], 0.8)), 1, 5))
                ratings.append((rated_at, visitorid, itemid, stars))
                if rng.random() < 0.45:
                    reviews.append((len(reviews) + 1, rated_at, visitorid, itemid, stars,
                                    str(rng.choice(REVIEW_TEXT[stars]))))

    events = pd.DataFrame(events, columns=["timestamp", "visitorid", "event", "itemid", "transactionid"])
    events["transactionid"] = events["transactionid"].astype("Int64")
    events = events.sort_values(["timestamp", "visitorid"], kind="stable").reset_index(drop=True)
    ratings = pd.DataFrame(ratings, columns=["timestamp", "visitorid", "itemid", "stars"])
    ratings = ratings.sort_values("timestamp", kind="stable").reset_index(drop=True)
    reviews = pd.DataFrame(reviews, columns=["review_id", "timestamp", "visitorid", "itemid", "stars", "text"])

    # Demo accounts: the most active shoppers, one per top category, so the
    # demo shows different tastes rather than eight shoppers who like the
    # same thing.
    activity = events["visitorid"].value_counts()
    category_of = products.set_index("itemid")["category"]
    chosen, seen_categories = [], set()
    for visitorid in activity.index:
        top = category_of.reindex(events.loc[events["visitorid"] == visitorid, "itemid"]).mode()
        top_category = sorted(top)[0] if len(top) else None
        if top_category in seen_categories:
            continue
        seen_categories.add(top_category)
        chosen.append(int(visitorid))
        if len(chosen) == N_SHOPPER_ACCOUNTS:
            break
    shoppers = pd.DataFrame({
        "visitorid": chosen,
        "display_name": [f"Demo shopper {chr(65 + i)}" for i in range(N_SHOPPER_ACCOUNTS)],
    })
    return events, ratings, reviews, shoppers


def generate(output_dir: Path = OUTPUT_DIR, seed: int = SEED) -> None:
    rng = np.random.default_rng(seed)
    artifacts = load_artifacts()

    products = build_catalog(rng, artifacts)
    personalities = assign_personalities(rng, products)
    events, ratings, reviews, shoppers = simulate(rng, products, personalities, artifacts)

    output_dir.mkdir(parents=True, exist_ok=True)
    products.to_csv(output_dir / "products.csv", index=False)
    events.to_csv(output_dir / "events.csv", index=False)
    ratings.to_csv(output_dir / "ratings.csv", index=False)
    reviews.to_csv(output_dir / "reviews.csv", index=False)
    item_properties(products, artifacts).to_csv(output_dir / "item_properties.csv", index=False)
    shoppers.to_csv(output_dir / "shoppers.csv", index=False)
    personalities.to_csv(output_dir / "personalities.csv", index=False)
    category_tree(products).to_csv(output_dir / "category_tree.csv", index=False)

    data = load_store_data(output_dir)
    if data.rejected:
        raise SystemExit(f"generated data has rejected rows: {data.rejected[:5]}")
    problems = check_category_tree(
        read_category_tree(output_dir / "category_tree.csv"),
        pd.read_csv(output_dir / "item_properties.csv"),
    )
    if problems:
        raise SystemExit(f"category tree problems: {problems}")
    unmatched = unmatched_ids(data, artifacts["item_to_index"], artifacts["user_history_count"])
    if unmatched["items"] or unmatched["visitors"]:
        raise SystemExit(f"IDs the pipeline doesn't train on: {unmatched}")

    counts = data.events["event"].value_counts().to_dict()
    print(f"products: {len(data.products)} in {data.products['category'].nunique()} categories")
    print(f"events: {len(data.events)} {counts}")
    print(f"shoppers: {data.events['visitorid'].nunique()}")
    print(f"ratings: {len(data.ratings)}, reviews: {len(data.reviews)}")
    print(f"written to {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    generate(args.output_dir, args.seed)
