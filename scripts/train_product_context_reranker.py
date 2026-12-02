"""Train a product-page reranker with a pre-label page item per shopper.

The page item is the shopper's first view in the reranker label window.
Candidates come from prior history; positive labels are later events.
Validation splits by shopper, so the same shopper never appears on both sides.

    MOTIVE_STORE=mock python -m scripts.train_product_context_reranker
"""

from __future__ import annotations

import json
import pickle

import numpy as np
import pandas as pd
from scipy.sparse import load_npz
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from scripts.build_reranker_covisitation import load_events
from src.config import get_config


def top_k_hit(frame: pd.DataFrame, scores: np.ndarray, k: int = 4) -> float:
    scored = frame[["visitorid", "label"]].copy()
    scored["score"] = scores
    top = scored.sort_values("score", ascending=False).groupby("visitorid").head(k)
    return float(top.groupby("visitorid")["label"].max().mean())


def main() -> None:
    config = get_config()
    frame = pd.read_pickle(config.training_data_path).copy()
    events = load_events(config)
    page_views = events[
        (events["datetime"] >= config.reranker_history_end)
        & (events["datetime"] < config.reranker_label_end)
        & (events["event"] == "view")
    ]
    first_view = (
        page_views.sort_values("timestamp").drop_duplicates("visitorid", keep="first")
        .set_index("visitorid")["itemid"]
    )
    frame["context_itemid"] = frame["visitorid"].map(first_view)
    frame = frame.dropna(subset=["context_itemid"]).copy()
    frame["context_itemid"] = frame["context_itemid"].astype(int)
    frame = frame[frame["itemid"] != frame["context_itemid"]].copy()

    with open(config.artifact_dir / "item_to_index.pkl", "rb") as file:
        item_to_index = pickle.load(file)
    matrix = load_npz(config.artifact_dir / "normalized_item_matrix.npz")
    similarities = (matrix @ matrix.T).toarray()
    context_index = frame["context_itemid"].map(item_to_index)
    candidate_index = frame["itemid"].map(item_to_index)
    valid = context_index.notna() & candidate_index.notna()
    frame["context_similarity"] = 0.0
    frame.loc[valid, "context_similarity"] = similarities[
        context_index[valid].astype(int).to_numpy(),
        candidate_index[valid].astype(int).to_numpy(),
    ]
    frame.loc[frame["context_itemid"] == frame["itemid"], "context_similarity"] = 0.0

    with open(config.covisitation_path, "rb") as file:
        covisitation = pickle.load(file)
    lookup = {
        (int(context), int(candidate)): float(score)
        for context, neighbors in covisitation.items()
        for candidate, score in neighbors
    }
    frame["context_covisitation_score"] = [
        lookup.get((int(context), int(candidate)), 0.0)
        for context, candidate in zip(frame["context_itemid"], frame["itemid"])
    ]

    with open(config.tree_model_path, "rb") as file:
        base_artifact = pickle.load(file)
    base_features = list(base_artifact["feature_columns"])
    frame["is_established"] = (frame["segment"] == "established").astype(int)
    features = base_features + ["context_similarity", "context_covisitation_score"]
    users = frame["visitorid"].unique()
    train_users, validation_users = train_test_split(users, test_size=0.2, random_state=42)
    train = frame[frame["visitorid"].isin(train_users)]
    validation = frame[frame["visitorid"].isin(validation_users)]

    model_settings = dict(
        max_iter=160, max_leaf_nodes=15, learning_rate=0.06,
        l2_regularization=1.0, random_state=42,
    )
    model = HistGradientBoostingClassifier(**model_settings)
    model.fit(train[features].astype(float), train["label"].astype(int))
    predictions = model.predict_proba(validation[features].astype(float))[:, 1]
    baseline = HistGradientBoostingClassifier(**model_settings)
    baseline.fit(train[base_features].astype(float), train["label"].astype(int))
    base_predictions = baseline.predict_proba(
        validation[base_features].astype(float)
    )[:, 1]
    report = {
        "store": config.name,
        "train_users": int(len(train_users)),
        "validation_users": int(len(validation_users)),
        "validation_rows": int(len(validation)),
        "base_auc": float(roc_auc_score(validation["label"], base_predictions)),
        "context_auc": float(roc_auc_score(validation["label"], predictions)),
        "base_top4_hit": top_k_hit(validation, base_predictions),
        "context_top4_hit": top_k_hit(validation, predictions),
    }
    scaled_base = pd.Series(base_predictions, index=validation.index)
    scaled_base = scaled_base.groupby(validation["visitorid"]).transform(
        lambda values: ((values - values.min()) / (values.max() - values.min()))
        if values.max() > values.min() else values * 0 + 1
    )
    report["blended_top4_hit"] = {
        str(weight): top_k_hit(
            validation,
            (1 - weight) * scaled_base.to_numpy()
            + weight * validation["context_similarity"].to_numpy(),
        )
        for weight in (0.0, 0.1, 0.2, 0.3, 0.5)
    }
    # Keep the currently served artifact until the new model proves better.
    if report["context_top4_hit"] > report["base_top4_hit"]:
        serving_model = HistGradientBoostingClassifier(**model_settings)
        serving_model.fit(frame[features].astype(float), frame["label"].astype(int))
        with open(config.product_context_model_path, "wb") as file:
            pickle.dump({"model": serving_model, "feature_columns": features,
                         "validation": report}, file)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
