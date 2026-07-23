"""Views for the demo music shop experience."""

import logging
from decimal import Decimal
from http import HTTPStatus
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ImproperlyConfigured
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView
from josephlovesjohn_site.site_urls import absolute_site_url

from .cart import (
    add_product,
    build_cart_summary,
    clear_cart,
    get_cart_lines,
    get_cart_products,
    remove_product,
    uk_shipping_total_for_lines,
)
from .downloads import build_download_response, download_asset_exists
from .emails import has_valid_download_access_token, send_order_confirmation_email
from .forms import CheckoutConsentForm
from .models import Order, OrderItem, PrintfulFulfillment, Product

stripe: Any | None = None
logger = logging.getLogger(__name__)

try:
    import stripe as stripe_sdk
except ImportError:  # pragma: no cover - exercised only when Stripe is not installed.
    pass
else:
    stripe = stripe_sdk


def _get_stripe_module():
    """Return the configured Stripe SDK module."""

    if stripe is None:
        raise ImproperlyConfigured("Stripe is not installed. Add the stripe package before enabling checkout.")
    if not settings.STRIPE_SECRET_KEY:
        raise ImproperlyConfigured("Set STRIPE_SECRET_KEY before using the hosted payment page.")

    stripe.api_key = settings.STRIPE_SECRET_KEY
    stripe.api_version = settings.STRIPE_API_VERSION
    return stripe


def _stripe_value(value, key, default=None):
    """Safely read a field from Stripe responses or test doubles."""

    if value is None:
        return default
    if isinstance(value, dict):
        return value.get(key, default)
    data = getattr(value, "_data", None)
    if isinstance(data, dict):
        return data.get(key, default)

    try:
        return value[key]
    except (KeyError, TypeError, IndexError):
        pass

    try:
        return getattr(value, key)
    except AttributeError:
        return default


def _stripe_mapping(value):
    """Normalize Stripe metadata/details objects to plain dictionaries."""

    if value is None:
        return {}
    if isinstance(value, dict):
        return value

    data = getattr(value, "_data", None)
    if isinstance(data, dict):
        return data

    return {}


def _stripe_identifier(value):
    """Normalize Stripe expandable IDs to a string."""

    if isinstance(value, str):
        return value
    return _stripe_value(value, "id", "")


def _remember_recent_order(request, order_id):
    """Persist a recently-paid order in the visitor's session."""

    recent_orders = request.session.get("shop_recent_orders", [])
    request.session["shop_recent_orders"] = [
        order_id,
        *[value for value in recent_orders if value != order_id],
    ][:10]
    request.session.modified = True


def _ensure_recent_session_can_access(request, order):
    """Restrict browser access to the session that completed payment."""
    allowed_orders = request.session.get("shop_recent_orders", [])
    if order.pk not in allowed_orders:
        raise Http404("Order not found")


def _has_download_email_access(request, item):
    """Return whether a signed email-download link authorizes this request."""
    return has_valid_download_access_token(item, request.GET.get("access", ""))


def _ensure_download_access(request, item):
    """Allow paid downloads through the recent checkout session or a signed email link."""
    order = item.order
    if not order.is_paid:
        raise Http404("Order not found")
    if _has_download_email_access(request, item):
        return

    _ensure_recent_session_can_access(request, order)


def _apply_paid_checkout_session_to_order(order, checkout_session):
    """Mark an order as paid when Stripe confirms a matching Checkout session."""
    metadata = _stripe_mapping(_stripe_value(checkout_session, "metadata", {}))
    if (
        _stripe_value(checkout_session, "status") != "complete"
        or _stripe_value(checkout_session, "payment_status") != "paid"
        or metadata.get("order_id") != str(order.pk)
    ):
        raise Http404("Order not found")

    customer_details = _stripe_mapping(_stripe_value(checkout_session, "customer_details", {}))
    customer_name = customer_details.get("name") or order.full_name
    customer_email = (
        customer_details.get("email")
        or _stripe_value(checkout_session, "customer_email")
        or order.email
    )
    update_fields: list[str] = []

    if customer_name != order.full_name:
        order.full_name = customer_name
        update_fields.append("full_name")
    if customer_email != order.email:
        order.email = customer_email
        update_fields.append("email")

    was_paid = order.is_paid
    order.mark_paid(payment_intent_id=_stripe_identifier(_stripe_value(checkout_session, "payment_intent")))
    if order.status != Order.Status.CONFIRMED or "status" not in update_fields:
        update_fields.extend(["status", "stripe_payment_intent_id", "paid_at"])

    order.save(update_fields=list(dict.fromkeys(update_fields)))
    return not was_paid


def _fulfill_checkout_session(checkout_session):
    """Confirm an order from a Stripe Checkout session payload."""
    metadata = _stripe_mapping(_stripe_value(checkout_session, "metadata", {}))
    order_id = metadata.get("order_id")
    session_id = _stripe_value(checkout_session, "id", "")
    if not order_id or not session_id:
        return None

    order = (
        Order.objects.filter(pk=order_id, stripe_checkout_session_id=session_id)
        .select_related("user")
        .first()
    )
    if order is None:
        return None

    _apply_paid_checkout_session_to_order(order, checkout_session)
    return order


@method_decorator(never_cache, name="dispatch")
class CheckoutView(View):
    """Launch Stripe Checkout for the current cart."""

    template_name = "shop/checkout.html"

    def _get_checkout_products(self, request):
        """Return the current cart products for checkout processing."""

        return get_cart_products(request)

    def _get_checkout_lines(self, request):
        """Return the current typed cart lines for checkout processing."""

        return get_cart_lines(request)

    def _redirect_empty_cart(self, request):
        """Return the standard empty-cart redirect response."""

        messages.info(request, "Your cart is empty. Add a download from the music page to continue.")
        return redirect("main_site:music")

    def _render_checkout(
        self,
        request,
        lines,
        *,
        form=None,
        checkout_error="",
        checkout_error_title="Stripe checkout is unavailable",
        checkout_canceled=False,
    ):
        """Render the checkout template with a normalized context."""

        return render(
            request,
            self.template_name,
            self._context(
                lines,
                form=form or CheckoutConsentForm(),
                checkout_error=checkout_error,
                checkout_error_title=checkout_error_title,
                checkout_canceled=checkout_canceled,
            ),
        )

    def _download_products_from_lines(self, lines):
        """Return downloadable Product instances from typed checkout lines."""

        return [line["product"] for line in lines if line["line_type"] == "download"]

    def _download_availability_error(self, products):
        """Return a user-facing error when one or more paid downloads are unavailable."""
        missing_titles = [
            product.title
            for product in products
            if any(not download_asset_exists(path) for path in product.download_asset_paths)
        ]
        if not missing_titles:
            return None

        if len(missing_titles) == 1:
            return (
                "A download is unavailable",
                f'"{missing_titles[0]}" is not available for delivery right now, so checkout has been paused. '
                "Please try again shortly or get in touch.",
            )

        return (
            "Some downloads are unavailable",
            "One or more tracks in your cart are not available for delivery right now, so checkout has been paused. "
            "Please try again shortly or get in touch.",
        )

    def get(self, request):
        """Start Stripe Checkout or render a fallback page if needed.

        :param request: Current HTTP request.
        :type request: django.http.HttpRequest
        :returns: Checkout page response.
        :rtype: django.http.HttpResponse
        """
        lines = self._get_checkout_lines(request)
        if not lines:
            return self._redirect_empty_cart(request)

        download_products = self._download_products_from_lines(lines)
        availability_error = self._download_availability_error(download_products)
        if availability_error:
            error_title, error_message = availability_error
            return self._render_checkout(
                request,
                lines,
                checkout_error=error_message,
                checkout_error_title=error_title,
            )

        if request.GET.get("canceled"):
            messages.info(request, "Checkout was canceled, so your cart is still waiting for you.")
            return self._render_checkout(request, lines, checkout_canceled=True)

        return self._render_checkout(request, lines)

    def post(self, request):
        """Start Stripe Checkout from a form POST as a compatibility fallback.

        :param request: Current HTTP request.
        :type request: django.http.HttpRequest
        :returns: Redirect or rendered error response.
        :rtype: django.http.HttpResponse
        """
        lines = self._get_checkout_lines(request)
        if not lines:
            return self._redirect_empty_cart(request)

        form = CheckoutConsentForm(request.POST)
        if not form.is_valid():
            return self._render_checkout(request, lines, form=form)

        download_products = self._download_products_from_lines(lines)
        availability_error = self._download_availability_error(download_products)
        if availability_error:
            error_title, error_message = availability_error
            return self._render_checkout(
                request,
                lines,
                form=form,
                checkout_error=error_message,
                checkout_error_title=error_title,
            )

        return self._start_checkout(request, lines, form=form)

    def _start_checkout(self, request, lines, *, form=None):
        """Create the pending order and redirect to Stripe Checkout."""

        order = self._build_order(request, lines)

        try:
            checkout_session = self._create_checkout_session(request, order)
        except ImproperlyConfigured as exc:
            order.delete()
            return self._render_checkout(request, lines, form=form, checkout_error=str(exc))
        except Exception:
            order.delete()
            return self._render_checkout(
                request,
                lines,
                form=form,
                checkout_error="Stripe checkout could not be started right now. Please try again in a moment.",
            )

        order.stripe_checkout_session_id = _stripe_value(checkout_session, "id", "")
        order.save(update_fields=["stripe_checkout_session_id"])
        return redirect(_stripe_value(checkout_session, "url"))

    def _build_order(self, request, lines):
        """Create a pending order from the current cart contents."""

        subtotal = sum((line["price"] for line in lines), Decimal("0.00"))
        shipping_total = uk_shipping_total_for_lines(lines)
        order = Order.objects.create(
            user=None,
            full_name="Guest checkout",
            email="",
            subtotal=subtotal,
            shipping_total=shipping_total,
            total=subtotal + shipping_total,
            notes="",
            status=Order.Status.PENDING,
        )

        for line in lines:
            if line["line_type"] == "download":
                product = line["product"]
                OrderItem.objects.create(
                    order=order,
                    line_type=OrderItem.LineType.DOWNLOAD,
                    product=product,
                    title_snapshot=product.title,
                    artist_snapshot=product.artist_name,
                    meta_snapshot=product.meta,
                    price_snapshot=product.price,
                    art_path_snapshot=product.art_path,
                    art_alt_snapshot=product.art_alt,
                    download_file_path=product.download_file_path,
                )
                continue

            merch_product = line["product"]
            variant = line["variant"]
            item = OrderItem.objects.create(
                order=order,
                line_type=OrderItem.LineType.MERCH,
                merch_product=merch_product,
                merch_variant=variant,
                title_snapshot=merch_product.title,
                artist_snapshot="JosephlovesJohn",
                meta_snapshot=variant.meta,
                price_snapshot=variant.price,
                art_path_snapshot=merch_product.mockup_image_path,
                art_alt_snapshot=merch_product.mockup_alt,
                download_file_path="",
            )
            PrintfulFulfillment.objects.create(
                order_item=item,
                sync_variant_id=variant.printful_sync_variant_id,
                quantity=item.quantity,
            )

        return order

    def _create_checkout_session(self, request, order):
        """Create the hosted Stripe Checkout session for the pending order."""

        stripe_module = _get_stripe_module()
        success_url = absolute_site_url(reverse("shop:success", kwargs={"order_id": order.pk}), request)
        cancel_url = absolute_site_url(reverse("shop:checkout"), request)
        currency = settings.STRIPE_CURRENCY

        line_items = []
        for item in order.items.all():
            unit_amount = int(item.price_snapshot * 100)
            line_items.append(
                {
                    "price_data": {
                        "currency": currency,
                        "product_data": {
                            "name": item.title_snapshot,
                            "description": item.meta_snapshot or item.artist_snapshot,
                        },
                        "unit_amount": unit_amount,
                    },
                    "quantity": 1,
                }
            )

        if order.shipping_total:
            line_items.append(
                {
                    "price_data": {
                        "currency": currency,
                        "product_data": {
                            "name": "UK shipping",
                            "description": "Flat UK delivery for physical merch",
                        },
                        "unit_amount": int(order.shipping_total * 100),
                    },
                    "quantity": 1,
                }
            )

        session_kwargs = {
            "mode": "payment",
            "success_url": f"{success_url}?session_id={{CHECKOUT_SESSION_ID}}",
            "cancel_url": f"{cancel_url}?canceled=1",
            "metadata": {"order_id": str(order.pk)},
            "payment_intent_data": {"metadata": {"order_id": str(order.pk)}},
            "line_items": line_items,
            "billing_address_collection": "required",
            "shipping_address_collection": {
                "allowed_countries": settings.SHOP_ALLOWED_COUNTRIES,
            },
        }
        if order.email:
            session_kwargs["customer_email"] = order.email

        return stripe_module.checkout.Session.create(**session_kwargs)

    def _context(
        self,
        lines,
        *,
        form,
        checkout_error="",
        checkout_error_title,
        checkout_canceled=False,
    ):
        """Build the checkout rendering context.

        :param lines: Typed cart lines in the cart.
        :type lines: list[dict[str, object]]
        :returns: Checkout template context.
        :rtype: dict[str, object]
        """
        subtotal = sum((line["price"] for line in lines), Decimal("0.00"))
        shipping_total = uk_shipping_total_for_lines(lines)
        total = subtotal + shipping_total
        checkout_items = []
        for line in lines:
            if line["line_type"] == "download":
                checkout_items.append(line["product"])
            else:
                checkout_items.append(line["variant"])
        return {
            "checkout_items": checkout_items,
            "checkout_analytics": {
                "item_count": len(checkout_items),
                "total_amount": f"{total:.2f}",
            },
            "checkout_subtotal_display": f"£{subtotal:.2f}",
            "checkout_shipping_display": f"£{shipping_total:.2f}",
            "checkout_total_display": f"£{total:.2f}",
            "checkout_has_merch": any(line["line_type"] == "merch" for line in lines),
            "checkout_has_downloads": any(line["line_type"] == "download" for line in lines),
            "form": form,
            "checkout_error": checkout_error,
            "checkout_error_title": checkout_error_title,
            "checkout_canceled": checkout_canceled,
        }


@method_decorator(never_cache, name="dispatch")
class OrderSuccessView(TemplateView):
    """Show the completed order and digital downloads."""

    template_name = "shop/success.html"

    def get_context_data(self, **kwargs):
        """Build the success-page context.

        :param kwargs: URL kwargs including the order ID.
        :type kwargs: dict[str, object]
        :returns: Success page context.
        :rtype: dict[str, object]
        :raises Http404: If the order should not be visible to the current user.
        """
        context = super().get_context_data(**kwargs)
        order = get_object_or_404(
            Order.objects.prefetch_related("items", "items__product", "items__merch_product", "items__merch_variant"),
            pk=kwargs["order_id"],
        )
        if self.request.GET.get("session_id"):
            self._synchronize_checkout_session(order)
        elif not order.is_paid:
            raise Http404("Order not found")
        _ensure_recent_session_can_access(self.request, order)
        context["order"] = order
        context["purchase_analytics"] = {
            "order_id": str(order.pk),
            "item_count": order.items.count(),
            "total_amount": f"{order.total:.2f}",
            "product_titles": ", ".join(item.title_snapshot for item in order.items.all()),
        }
        return context

    def _synchronize_checkout_session(self, order):
        """Verify the returned Stripe session and unlock the download page."""

        session_id = self.request.GET.get("session_id", "")
        if not session_id or session_id != order.stripe_checkout_session_id:
            raise Http404("Order not found")

        stripe_module = _get_stripe_module()
        checkout_session = stripe_module.checkout.Session.retrieve(
            session_id,
            expand=["payment_intent"],
        )
        order_was_just_confirmed = _apply_paid_checkout_session_to_order(order, checkout_session)
        clear_cart(self.request)
        _remember_recent_order(self.request, order.pk)
        email_was_sent = False
        try:
            email_was_sent = send_order_confirmation_email(self.request, order)
        except Exception:  # pragma: no cover - exercised in production mail failures.
            if order.has_download_items:
                messages.warning(
                    self.request,
                    "Payment is confirmed and your downloads are ready below, "
                    "but the confirmation email could not be sent just yet.",
                )
            else:
                messages.warning(
                    self.request,
                    "Payment is confirmed, but the confirmation email could not be sent just yet.",
                )
        if order_was_just_confirmed:
            if order.has_download_items and order.has_merch_items:
                success_message = "Payment confirmed. Your downloads are ready below, and your merch order is recorded."
            elif order.has_download_items:
                success_message = "Payment confirmed. Your music is ready below."
            else:
                success_message = "Payment confirmed. Your merch order is recorded."
            if email_was_sent:
                success_message = f"{success_message} A confirmation email has been sent."
            messages.success(self.request, success_message)


@method_decorator(never_cache, name="dispatch")
class OrderDownloadView(View):
    """Deliver a purchased file to an authorized customer."""

    def get(self, request, item_id):
        """Redirect to a signed download URL or stream a local private file."""
        item = get_object_or_404(OrderItem.objects.select_related("order"), pk=item_id)
        if item.line_type != OrderItem.LineType.DOWNLOAD:
            raise Http404("Download not found")
        _ensure_download_access(request, item)
        order = item.order
        requested_format = request.GET.get("format", "mp3").strip().lower() or "mp3"
        relative_path = item.download_file_for_format(requested_format)
        if not relative_path:
            raise Http404("Download not found")

        download_name = relative_path.rsplit("/", 1)[-1] or f"order-{order.pk}-download"
        response = build_download_response(relative_path, download_name=download_name)
        if isinstance(response, FileResponse):
            return response
        return response


@method_decorator(csrf_exempt, name="dispatch")
class StripeWebhookView(View):
    """Receive Stripe webhook events for Checkout fulfillment."""

    http_method_names = ["post"]

    def post(self, request):
        """Verify and handle signed Stripe webhook payloads."""
        if not settings.STRIPE_WEBHOOK_SECRET:
            return HttpResponse(status=HTTPStatus.BAD_REQUEST)

        stripe_module = _get_stripe_module()
        signature = request.headers.get("Stripe-Signature", "")
        try:
            event = stripe_module.Webhook.construct_event(
                payload=request.body,
                sig_header=signature,
                secret=settings.STRIPE_WEBHOOK_SECRET,
            )
        except Exception:
            return HttpResponse(status=HTTPStatus.BAD_REQUEST)

        event_type = _stripe_value(event, "type", "")
        event_data = _stripe_value(event, "data", {}) or {}
        checkout_session = _stripe_value(event_data, "object")

        if event_type in {"checkout.session.completed", "checkout.session.async_payment_succeeded"}:
            try:
                order = _fulfill_checkout_session(checkout_session)
                if order is not None:
                    try:
                        send_order_confirmation_email(request, order)
                    except Exception:  # pragma: no cover - exercised in production mail failures.
                        logger.exception("Checkout webhook confirmed payment but failed to send the download email.")
            except Http404:
                pass

        return HttpResponse(status=HTTPStatus.OK)


@require_POST
@never_cache
def cart_add(request, slug):
    """Add the requested product to the session cart.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :param slug: Product slug.
    :type slug: str
    :returns: JSON cart summary.
    :rtype: django.http.JsonResponse
    """
    product = get_object_or_404(Product, slug=slug, is_published=True)
    add_product(request, product)
    return JsonResponse(build_cart_summary(request))


@require_POST
@never_cache
def cart_remove(request, slug):
    """Remove the requested product from the session cart.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :param slug: Product slug.
    :type slug: str
    :returns: JSON cart summary.
    :rtype: django.http.JsonResponse
    """
    product = get_object_or_404(Product, slug=slug, is_published=True)
    remove_product(request, product)
    return JsonResponse(build_cart_summary(request))
