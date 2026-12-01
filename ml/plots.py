"""Static report chart (Matplotlib/Seaborn). Run from project root: python -m ml.plots"""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from shop.models import OrderItem
from ml.segmentation import segment_customers

df = pd.DataFrame(OrderItem.objects.values("order__user_id", "order_id", "quantity", "unit_price"))
df = df.rename(columns={"order__user_id": "user_id"})
df["revenue"] = df["quantity"] * df["unit_price"].astype(float)
c = segment_customers(df)["customers"]
sns.scatterplot(data=c, x="orders", y="spend", hue="segment", s=70)
plt.title("Customer segments (K-Means)")
plt.tight_layout()
plt.savefig("segments.png", dpi=150)
print("saved segments.png")
