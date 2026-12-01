"""Hybrid recommender.
1. Content-based: cosine similarity between a weighted profile vector and each product vector.
2. Collaborative (item-item co-purchase): only used when the user has purchase history AND the
   store has at least MIN_BUYERS_FOR_CF distinct buyers. Otherwise it is skipped.
3. Rule-based fallback: used if scikit-learn is not installed.
Every result carries human-readable reasons, and the response names the method that ran."""
import numpy as np

try:
    from sklearn.metrics.pairwise import cosine_similarity
    HAVE_SKLEARN = True
except ImportError:  # pragma: no cover
    HAVE_SKLEARN = False

TYPES = ["Oily", "Dry", "Combination", "Normal", "Sensitive"]
CONCERNS = ["Acne", "Pigmentation", "Dryness", "Uneven skin tone", "Dullness"]
FLAGS = ["Vegan", "Fragrance-free"]
CATS = ["Cleansers", "Moisturizers", "Sunscreens", "Serums", "Face Masks", "Wellness Products"]
W = {"type": 3.0, "concern": 2.0, "cat": 2.0, "flag": 1.0}
MIN_BUYERS_FOR_CF = 30

def _onehot(items, vocab, w):
    return [w if v in items else 0.0 for v in vocab]

def _user_vec(p):
    cat = [p["category"]] if p.get("category") and p["category"] != "Any" else []
    return np.array(_onehot([p["skin_type"]], TYPES, W["type"]) + _onehot(p["concerns"], CONCERNS, W["concern"])
                    + _onehot(cat, CATS, W["cat"]) + _onehot(p["preferences"], FLAGS, W["flag"]))

def _prod_vec(x):
    return np.array(_onehot(x["skin_types"], TYPES, 1) + _onehot(x["concerns"], CONCERNS, 1)
                    + _onehot([x["category"]], CATS, 1) + _onehot(x["flags"], FLAGS, 1))

def _reasons(p, x):
    r = []
    if p["skin_type"] in x["skin_types"]: r.append(f"formulated for {p['skin_type'].lower()} skin")
    hit = [c for c in p["concerns"] if c in x["concerns"]]
    if hit: r.append("targets " + ", ".join(h.lower() for h in hit))
    if p.get("category") and p["category"] == x["category"]: r.append("is in your preferred category")
    f = [f for f in p["preferences"] if f in x["flags"]]
    if f: r.append("is " + " and ".join(a.lower() for a in f))
    r.append(f"has an average rating of {x['rating']:.1f}")
    return r

def _collab_scores(purchases, user_id):
    """Item-item cosine similarity on the user x product purchase matrix."""
    import pandas as pd
    df = pd.DataFrame(purchases, columns=["user", "product"]).drop_duplicates()
    if df["user"].nunique() < MIN_BUYERS_FOR_CF or user_id not in set(df["user"]):
        return None
    m = pd.crosstab(df["user"], df["product"])
    sim = pd.DataFrame(cosine_similarity(m.T), index=m.columns, columns=m.columns)
    owned = list(m.columns[m.loc[user_id] > 0])
    s = sim[owned].sum(axis=1).drop(owned, errors="ignore")
    return (s / s.max()).to_dict() if len(s) and s.max() > 0 else None

def _rule_score(p, x):
    s = 3 * (p["skin_type"] in x["skin_types"]) + 2 * len([c for c in p["concerns"] if c in x["concerns"]])
    s += 2 * (p.get("category") == x["category"]) + len([f for f in p["preferences"] if f in x["flags"]])
    return s / 10

def recommend(profile, products, purchases=None, user_id=None, top_n=6):
    budget = profile.get("budget_max")
    budget = float(budget) if budget is not None else None
    collab = _collab_scores(purchases, user_id) if (HAVE_SKLEARN and purchases and user_id) else None
    if HAVE_SKLEARN:
        content = cosine_similarity(_user_vec(profile).reshape(1, -1), np.array([_prod_vec(x) for x in products]))[0]
        method = "hybrid (content-based + collaborative)" if collab else "content-based (cosine similarity)"
    else:
        content = np.array([_rule_score(profile, x) for x in products])
        method = "rule-based fallback (scikit-learn not installed)"
    out = []
    for x, c in zip(products, content):
        score = 0.75 * c + 0.25 * (x["rating"] / 5.0)
        if collab:
            score = 0.65 * c + 0.2 * (x["rating"] / 5.0) + 0.15 * collab.get(x["id"], 0.0)
        reasons = _reasons(profile, x)
        if budget is not None:
            if x["price"] > budget: score *= 0.5
            else: reasons.insert(-1, "fits your budget")
        if profile["skin_type"] not in x["skin_types"]: score *= 0.6
        out.append({"product_id": x["id"], "score": round(float(score), 4), "reasons": reasons})
    out.sort(key=lambda r: r["score"], reverse=True)
    return {"method": method, "results": out[:top_n]}
