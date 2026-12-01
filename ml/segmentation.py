"""K-Means customer segmentation on purchase behaviour (orders, total spend, average order value)."""
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

def segment_customers(df, k=4, seed=42):
    """df columns: user_id, order_id, revenue. Returns {'customers': DataFrame, 'summary': [...]}"""
    g = df.groupby("user_id").agg(orders=("order_id", "nunique"), spend=("revenue", "sum")).reset_index()
    g["aov"] = g["spend"] / g["orders"]
    if len(g) < k:
        g["segment"] = "Not enough customers to segment"
        return {"customers": g, "summary": []}
    X = StandardScaler().fit_transform(g[["orders", "spend", "aov"]])
    g["cluster"] = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(X)
    c = g.groupby("cluster")[["orders", "spend", "aov"]].mean()
    names, left = {}, set(c.index)
    for label, col, fn in [("Frequent Buyers", "orders", "idxmax"), ("Premium Customers", "aov", "idxmax"),
                           ("Budget-Conscious Customers", "spend", "idxmin")]:
        pick = getattr(c.loc[sorted(left), col], fn)()
        names[pick] = label
        left.discard(pick)
    for i in left:
        names[i] = "Occasional Buyers"
    g["segment"] = g["cluster"].map(names)
    s = g.groupby("segment").agg(customers=("user_id", "count"), avg_orders=("orders", "mean"),
                                 avg_spend=("spend", "mean"), avg_order_value=("aov", "mean")).round(2)
    return {"customers": g, "summary": s.reset_index().to_dict("records")}
