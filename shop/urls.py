from django.urls import path
from . import views as v
urlpatterns = [
    path("auth/register/", v.RegisterView.as_view()),
    path("auth/login/", v.LoginView.as_view()),
    path("products/", v.ProductList.as_view()),
    path("products/<int:pk>/", v.ProductDetail.as_view()),
    path("recommend/", v.RecommendView.as_view()),
    path("orders/", v.OrderListCreate.as_view()),
    path("reviews/", v.ReviewCreate.as_view()),
    path("wishlist/", v.WishlistView.as_view()),
    path("analytics/", v.AnalyticsView.as_view()),
    path("demo-payment-qr/", v.DemoPaymentQrView.as_view(), name="demo-payment-qr"),
]
