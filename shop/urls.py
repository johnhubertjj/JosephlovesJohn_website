"""URL patterns for the reusable shop flow."""

from django.urls import path

from .views import (
    CheckoutView,
    OrderDownloadView,
    OrderSuccessView,
    StripeWebhookView,
    cart_add,
    cart_remove,
)

app_name = "shop"

urlpatterns = [
    path("cart/add/<slug:slug>/", cart_add, name="cart_add"),
    path("cart/remove/<slug:slug>/", cart_remove, name="cart_remove"),
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("stripe/webhook/", StripeWebhookView.as_view(), name="stripe_webhook"),
    path("download/<int:item_id>/", OrderDownloadView.as_view(), name="download"),
    path("success/<int:order_id>/", OrderSuccessView.as_view(), name="success"),
]
