from django.contrib.auth.models import User
from rest_framework import serializers
from .models import Product, Order, Review

class ProductSerializer(serializers.ModelSerializer):
    rating = serializers.FloatField(read_only=True)
    review_count = serializers.IntegerField(read_only=True)
    skin_types = serializers.SerializerMethodField()
    concerns = serializers.SerializerMethodField()
    flags = serializers.SerializerMethodField()
    class Meta:
        model = Product
        fields = ["id", "name", "category", "price", "description", "skin_types",
                  "concerns", "flags", "rating", "review_count", "image_url"]
    def get_skin_types(self, o): return o.skin_type_list()
    def get_concerns(self, o): return o.concern_list()
    def get_flags(self, o): return o.flag_list()

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=True)
    class Meta:
        model = User
        fields = ["username", "email", "password"]
    def validate_email(self, v):
        if User.objects.filter(email__iexact=v).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return v
    def create(self, d):
        return User.objects.create_user(**d)

class ProfileInputSerializer(serializers.Serializer):
    age_group = serializers.ChoiceField(["Under 20", "20-29", "30-39", "40+"])
    skin_type = serializers.ChoiceField(["Oily", "Dry", "Combination", "Normal", "Sensitive"])
    concerns = serializers.ListField(child=serializers.ChoiceField(
        ["Acne", "Pigmentation", "Dryness", "Uneven skin tone", "Dullness"]), required=False, default=list)
    category = serializers.CharField(required=False, allow_blank=True, default="")
    budget_max = serializers.DecimalField(max_digits=7, decimal_places=2, required=False, allow_null=True, default=None)
    preferences = serializers.ListField(child=serializers.CharField(), required=False, default=list)

class OrderItemInput(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity = serializers.IntegerField(min_value=1, max_value=20)

class OrderSerializer(serializers.ModelSerializer):
    items = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()
    class Meta:
        model = Order
        fields = ["id", "created_at", "items", "total"]
    def get_items(self, o):
        return [{"product": i.product.name, "quantity": i.quantity, "unit_price": str(i.unit_price)} for i in o.items.all()]
    def get_total(self, o):
        return str(sum(i.unit_price * i.quantity for i in o.items.all()))

class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    class Meta:
        model = Review
        fields = ["id", "product", "user", "rating", "comment", "created_at"]
    def validate_rating(self, v):
        if not 1 <= v <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return v
