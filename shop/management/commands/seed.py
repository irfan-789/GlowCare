import csv, random
from datetime import timedelta
from pathlib import Path
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify
from shop.models import Campaign, Order, OrderItem, Product, Review

class Command(BaseCommand):
    help = "Load sample products plus clearly-labelled demo customers, orders, reviews and campaigns."
    def handle(self, *a, **o):
        random.seed(7)
        Campaign.objects.all().delete()
        User.objects.filter(username__startswith="demo_").delete()
        Product.objects.all().delete()
        path = Path(__file__).resolve().parents[3] / "data" / "products.csv"
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                Product.objects.create(name=r["name"], category=r["category"], price=r["price"],
                    skin_types=r["skin_types"], concerns=r["concerns"], flags=r["flags"],
                    base_rating=r["rating"], description=r["description"],
                    image_url=f"/static/images/{slugify(r['name']).replace('-', '_')}.svg")
        prods = list(Product.objects.all())
        now = timezone.now()
        # Behavioural archetypes (orders, price ceiling) so K-Means has structure to find. Demo data only.
        arche = [(14, 28), (4, 55), (3, 18), (1, 30)]
        for i in range(80):
            n, budget = arche[i % 4]
            u = User.objects.create_user(f"demo_{i}", f"demo{i}@example.com")
            pool = [p for p in prods if float(p.price) <= budget * 1.4] or prods
            for _ in range(max(1, int(random.gauss(n, 1)))):
                order = Order.objects.create(user=u)
                Order.objects.filter(pk=order.pk).update(created_at=now - timedelta(days=random.randint(0, 330)))
                for p in random.sample(pool, min(len(pool), random.randint(1, 3))):
                    OrderItem.objects.create(order=order, product=p, quantity=1, unit_price=p.price)
                    if random.random() < .25:
                        Review.objects.update_or_create(product=p, user=u,
                            defaults={"rating": random.choice([3, 4, 4, 5, 5]), "comment": "Demo review"})
        for n, ch, sp, cv, rv in [("Spring Glow", "Email", 1200, 180, 7400), ("Creator Collab", "Social", 3500, 260, 9800),
                                  ("Search Ads", "Search", 2800, 310, 12600), ("Referral Month", "Referral", 900, 140, 5200)]:
            Campaign.objects.create(name=n, channel=ch, spend=sp, conversions=cv, revenue=rv, is_sample=True)
        self.stdout.write(self.style.SUCCESS("Seeded sample data (users are prefixed demo_)."))
