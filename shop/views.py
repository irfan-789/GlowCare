from decimal import Decimal, InvalidOperation
from io import BytesIO
import re

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Avg, Count, F, Q
from django.db.models.functions import Coalesce
from django.http import HttpResponse
import qrcode
from qrcode.image.svg import SvgPathImage
from rest_framework import generics, permissions
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from ml.recommender import recommend
from ml.segmentation import segment_customers
from .models import Campaign, Order, OrderItem, Product, Review, SkinProfile, WishlistItem
from .serializers import (OrderItemInput, OrderSerializer, ProductSerializer, ProfileInputSerializer,
                          RegisterSerializer, ReviewSerializer)


class DemoPaymentQrView(APIView):
    def get(self, request):
        reference = request.query_params.get("reference", "")
        amount_text = request.query_params.get("amount", "")
        try:
            amount = Decimal(amount_text)
        except InvalidOperation:
            amount = Decimal("NaN")

        if not re.fullmatch(r"GC-DEMO-[A-F0-9]{8}", reference):
            return Response({"detail": "Invalid demo payment reference."}, 400)
        if not amount.is_finite() or amount <= 0 or amount > Decimal("1000000"):
            return Response({"detail": "Invalid demo payment amount."}, 400)

        payload = f"GLOWCARE DEMO ONLY | {reference} | USD {amount:.2f} | NO PAYMENT"
        qr = qrcode.QRCode(box_size=8, border=4)
        qr.add_data(payload)
        qr.make(fit=True)
        image = qr.make_image(image_factory=SvgPathImage)
        output = BytesIO()
        image.save(output)
        return HttpResponse(output.getvalue(), content_type="image/svg+xml")


def products_qs():
    return Product.objects.annotate(
        rating=Coalesce(Avg("reviews__rating"), F("base_rating")),
        review_count=Count("reviews"))

class RegisterView(APIView):
    def post(self, request):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = s.save()
        return Response({"token": Token.objects.get_or_create(user=user)[0].key, "username": user.username}, 201)

class LoginView(APIView):
    def post(self, request):
        u = authenticate(username=request.data.get("username"), password=request.data.get("password"))
        if not u:
            return Response({"detail": "Incorrect username or password."}, 400)
        return Response({"token": Token.objects.get_or_create(user=u)[0].key, "username": u.username})

class ProductList(generics.ListAPIView):
    serializer_class = ProductSerializer
    def get_queryset(self):
        qs, p = products_qs(), self.request.query_params
        if p.get("q"):
            qs = qs.filter(Q(name__icontains=p["q"]) | Q(category__icontains=p["q"]))
        if p.get("category"):
            qs = qs.filter(category=p["category"])
        order = {"price": "price", "-price": "-price", "rating": "-rating"}.get(p.get("ordering"), "id")
        return qs.order_by(order)

class ProductDetail(generics.RetrieveAPIView):
    serializer_class = ProductSerializer
    def get_queryset(self): return products_qs()

class RecommendView(APIView):
    def post(self, request):
        s = ProfileInputSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        prof = s.validated_data
        if request.user.is_authenticated:
            SkinProfile.objects.create(
                user=request.user, age_group=prof["age_group"], skin_type=prof["skin_type"],
                concerns=",".join(prof["concerns"]), category=prof["category"],
                budget_max=prof["budget_max"], preferences=",".join(prof["preferences"]))
        plist = list(products_qs())
        prods = [{"id": p.id, "category": p.category, "price": float(p.price), "rating": float(p.rating),
                  "skin_types": p.skin_type_list(), "concerns": p.concern_list(), "flags": p.flag_list()}
                 for p in plist]
        pairs = list(OrderItem.objects.values_list("order__user_id", "product_id"))
        uid = request.user.id if request.user.is_authenticated else None
        out = recommend(prof, prods, purchases=pairs, user_id=uid)
        by_id = {p.id: p for p in plist}
        for r in out["results"]:
            r["product"] = ProductSerializer(by_id[r["product_id"]]).data
        out["disclaimer"] = "General cosmetic suggestions only, not a medical diagnosis."
        return Response(out)

class OrderListCreate(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        qs = Order.objects.filter(user=request.user).prefetch_related("items__product")
        return Response(OrderSerializer(qs, many=True).data)
    @transaction.atomic
    def post(self, request):
        s = OrderItemInput(data=request.data.get("items", []), many=True)
        s.is_valid(raise_exception=True)
        if not s.validated_data:
            return Response({"detail": "Cart is empty."}, 400)
        order = Order.objects.create(user=request.user)
        for i in s.validated_data:
            OrderItem.objects.create(order=order, product=i["product"], quantity=i["quantity"], unit_price=i["product"].price)
        return Response(OrderSerializer(order).data, 201)

class ReviewCreate(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        s = ReviewSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        obj, _ = Review.objects.update_or_create(
            product=s.validated_data["product"], user=request.user,
            defaults={"rating": s.validated_data["rating"], "comment": s.validated_data.get("comment", "")})
        return Response(ReviewSerializer(obj).data, 201)

class WishlistView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        ids = WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True)
        return Response(ProductSerializer(products_qs().filter(id__in=ids), many=True).data)
    def post(self, request):  # toggles
        pid = request.data.get("product")
        obj, created = WishlistItem.objects.get_or_create(user=request.user, product_id=pid)
        if not created:
            obj.delete()
        return Response({"wishlisted": created})

class AnalyticsView(APIView):
    def get(self, request):
        import pandas as pd
        rows = list(OrderItem.objects.values("order__user_id", "order_id", "order__created_at",
                                             "product__category", "quantity", "unit_price"))
        df = pd.DataFrame(rows)
        sample = User.objects.filter(username__startswith="demo_").exists()
        data = {
            "data_source": "sample (seeded demo data)" if sample else "application data",
            "total_customers": User.objects.filter(is_staff=False).count(),
            "total_products": Product.objects.count(),
            "average_rating": round(products_qs().aggregate(a=Avg("rating"))["a"] or 0, 2),
            "campaigns": [{"name": c.name, "channel": c.channel, "spend": float(c.spend),
                           "conversions": c.conversions, "revenue": float(c.revenue),
                           "roas": round(float(c.revenue) / float(c.spend), 2), "is_sample": c.is_sample}
                          for c in Campaign.objects.all()],
        }
        if df.empty:
            data.update(categories=[], monthly_sales=[], repeat_purchase_rate=0, segments=[])
            return Response(data)
        df["unit_price"] = df["unit_price"].astype(float)
        df["revenue"] = df["quantity"] * df["unit_price"]
        df["month"] = pd.to_datetime(df["order__created_at"]).dt.strftime("%Y-%m")
        data["categories"] = (df.groupby("product__category")["quantity"].sum()
                              .sort_values(ascending=False).reset_index()
                              .rename(columns={"product__category": "category", "quantity": "units"}).to_dict("records"))
        data["monthly_sales"] = df.groupby("month")["revenue"].sum().round(2).reset_index().to_dict("records")
        orders_per_user = df.groupby("order__user_id")["order_id"].nunique()
        data["repeat_purchase_rate"] = round(float((orders_per_user > 1).mean()), 3)
        data["segments"] = segment_customers(df.rename(columns={"order__user_id": "user_id"}))["summary"]
        return Response(data)
