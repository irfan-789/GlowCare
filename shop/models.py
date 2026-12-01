from django.contrib.auth.models import User
from django.db import models

def _csv(s):
    return [x.strip() for x in s.split(",") if x.strip()]

class Product(models.Model):
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=40)
    price = models.DecimalField(max_digits=7, decimal_places=2)
    description = models.TextField(blank=True)
    skin_types = models.CharField(max_length=120, help_text="comma separated")
    concerns = models.CharField(max_length=200, blank=True, help_text="comma separated")
    flags = models.CharField(max_length=120, blank=True, help_text="e.g. Vegan, Fragrance-free")
    base_rating = models.FloatField(default=4.0)
    image_url = models.URLField(blank=True)
    def skin_type_list(self): return _csv(self.skin_types)
    def concern_list(self): return _csv(self.concerns)
    def flag_list(self): return _csv(self.flags)
    def __str__(self): return self.name

class SkinProfile(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="profiles")
    age_group = models.CharField(max_length=20)
    skin_type = models.CharField(max_length=20)
    concerns = models.CharField(max_length=200, blank=True)
    category = models.CharField(max_length=40, blank=True)
    budget_max = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    preferences = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=7, decimal_places=2)

class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: unique_together = ("product", "user")

class WishlistItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wishlist")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    class Meta: unique_together = ("user", "product")

class Campaign(models.Model):
    name = models.CharField(max_length=80)
    channel = models.CharField(max_length=40)
    spend = models.DecimalField(max_digits=9, decimal_places=2)
    conversions = models.PositiveIntegerField()
    revenue = models.DecimalField(max_digits=9, decimal_places=2)
    is_sample = models.BooleanField(default=True)
