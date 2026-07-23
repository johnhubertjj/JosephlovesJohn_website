"""Session-backed cart helpers for the shop."""

from decimal import Decimal
from hashlib import sha256

from django.conf import settings
from django.core.cache import cache
from django.urls import reverse

from .models import Product

CART_SESSION_KEY = "shop_cart"
MUSIC_CART_PREFIX = "music:"
MERCH_CART_PREFIX = "merch:"  # Legacy entries are ignored now that merch checkout is hosted by Fourthwall.


def _money(value):
    """Return a Decimal amount normalized to two places."""
    return Decimal(str(value)).quantize(Decimal("0.01"))


def uk_shipping_total_for_lines(lines):
    """Return the configured UK shipping charge for a cart/order line list."""
    if not any(line["line_type"] == "merch" for line in lines):
        return Decimal("0.00")
    return _money(getattr(settings, "SHOP_UK_SHIPPING_CHARGE", "4.95"))


def _music_cart_key(slug):
    """Return the normalized cart key for a music product."""
    return f"{MUSIC_CART_PREFIX}{slug}"


def _cart_key_value(cart_key):
    """Return the model lookup value encoded in a normalized cart key."""
    if cart_key.startswith(MUSIC_CART_PREFIX):
        return cart_key.removeprefix(MUSIC_CART_PREFIX)
    return cart_key


def _get_cart_store(request):
    """Return the mutable cart payload stored in the session.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :returns: Session cart payload.
    :rtype: list[str]
    """
    cart = request.session.get(CART_SESSION_KEY)
    if isinstance(cart, list):
        return cart
    return []


def get_cart_keys(request):
    """Return normalized cart line keys from the session."""
    keys = []
    for item in _get_cart_store(request):
        if not isinstance(item, str):
            continue
        item = item.strip()
        if not item:
            continue
        if item.startswith(MUSIC_CART_PREFIX):
            keys.append(item)
        elif item.startswith(MERCH_CART_PREFIX):
            continue
        else:
            keys.append(_music_cart_key(item))
    return keys


def save_cart_keys(request, keys):
    """Persist normalized cart line keys to the session."""
    normalized_keys = list(keys)
    if all(key.startswith(MUSIC_CART_PREFIX) for key in normalized_keys):
        request.session[CART_SESSION_KEY] = [_cart_key_value(key) for key in normalized_keys]
    else:
        request.session[CART_SESSION_KEY] = normalized_keys
    request.session.modified = True


def get_cart_slugs(request):
    """Return the ordered product slugs stored in the cart.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :returns: Ordered cart slugs.
    :rtype: list[str]
    """
    return [
        _cart_key_value(key)
        for key in get_cart_keys(request)
        if key.startswith(MUSIC_CART_PREFIX)
    ]


def save_cart_slugs(request, slugs):
    """Persist the supplied slugs to the session cart.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :param slugs: Ordered cart slugs to store.
    :type slugs: list[str]
    :returns: ``None``.
    :rtype: None
    """
    request.session[CART_SESSION_KEY] = list(slugs)
    request.session.modified = True


def add_product(request, product):
    """Add a product to the cart if it is not already present.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :param product: Product to add.
    :type product: shop.models.Product
    :returns: ``None``.
    :rtype: None
    """
    keys = get_cart_keys(request)
    cart_key = _music_cart_key(product.slug)
    if cart_key not in keys:
        keys.append(cart_key)
        save_cart_keys(request, keys)


def remove_product(request, product):
    """Remove a product from the cart.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :param product: Product to remove.
    :type product: shop.models.Product
    :returns: ``None``.
    :rtype: None
    """
    cart_key = _music_cart_key(product.slug)
    keys = [key for key in get_cart_keys(request) if key != cart_key]
    save_cart_keys(request, keys)


def clear_cart(request):
    """Empty the cart after a successful checkout.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :returns: ``None``.
    :rtype: None
    """
    if CART_SESSION_KEY in request.session:
        del request.session[CART_SESSION_KEY]
        request.session.modified = True


def get_cart_products(request):
    """Return published products in the same order as the session cart.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :returns: Ordered published products.
    :rtype: list[shop.models.Product]
    """
    slugs = get_cart_slugs(request)
    if not slugs:
        return []

    products_by_slug = {
        product.slug: product
        for product in Product.objects.filter(is_published=True, slug__in=slugs)
    }
    return [products_by_slug[slug] for slug in slugs if slug in products_by_slug]


def get_cart_lines(request):
    """Return published digital-download lines in session-cart order."""
    keys = get_cart_keys(request)
    if not keys:
        return []

    product_slugs = [
        _cart_key_value(key)
        for key in keys
    ]

    products_by_slug = {
        product.slug: product
        for product in Product.objects.filter(is_published=True, slug__in=product_slugs)
    }
    lines = []
    for key in keys:
        value = _cart_key_value(key)
        product = products_by_slug.get(value)
        if product is None:
            continue
        lines.append(
            {
                "key": key,
                "line_type": "download",
                "product": product,
                "variant": None,
                "price": product.price,
            }
        )
    return lines


def empty_cart_summary():
    """Return the default empty cart payload used by templates and JSON responses."""
    return {
        "items": [],
        "item_count": 0,
        "subtotal": "0.00",
        "subtotal_display": "£0.00",
        "shipping_total": "0.00",
        "shipping_total_display": "£0.00",
        "total": "0.00",
        "total_display": "£0.00",
        "has_merch_items": False,
        "has_download_items": False,
        "is_empty": True,
        "checkout_url": reverse("shop:checkout"),
    }


def _cart_summary_cache_key(slugs):
    """Build a cache key for the current cart contents."""
    raw_key = f"{','.join(slugs)}:{getattr(settings, 'SHOP_UK_SHIPPING_CHARGE', '4.95')}"
    digest = sha256(raw_key.encode("utf-8")).hexdigest()
    return f"shop-cart-summary:{digest}"


def build_cart_summary(request, *, use_cache=False):
    """Build the cart payload used by templates and JSON responses.

    :param request: Current HTTP request.
    :type request: django.http.HttpRequest
    :returns: Structured cart summary for rendering.
    :rtype: dict[str, object]
    """
    cart_keys = get_cart_keys(request)
    if not cart_keys:
        return empty_cart_summary()

    cache_ttl = max(getattr(settings, "CART_SUMMARY_CACHE_TTL", 0), 0)
    cache_key = ""
    if use_cache and cache_ttl > 0:
        cache_key = _cart_summary_cache_key(cart_keys)
        cached_summary = cache.get(cache_key)
        if cached_summary is not None:
            return cached_summary

    lines = get_cart_lines(request)
    subtotal = sum((line["price"] for line in lines), Decimal("0.00"))
    shipping_total = uk_shipping_total_for_lines(lines)
    total = subtotal + shipping_total
    items = []

    for line in lines:
        product = line["product"]
        items.append(
            {
                "key": line["key"],
                "line_type": "download",
                "slug": product.slug,
                "title": product.title,
                "artist_name": product.artist_name,
                "meta": product.meta,
                "price": str(product.price),
                "price_display": product.price_display,
                "art_path": product.art_path,
                "art_url": product.art_url,
                "art_alt": product.art_alt or product.title,
                "remove_url": reverse("shop:cart_remove", kwargs={"slug": product.slug}),
            }
        )

    summary = {
        "items": items,
        "item_count": len(items),
        "subtotal": str(subtotal),
        "subtotal_display": f"£{subtotal:.2f}",
        "shipping_total": str(shipping_total),
        "shipping_total_display": f"£{shipping_total:.2f}",
        "total": str(total),
        "total_display": f"£{total:.2f}",
        "has_merch_items": any(line["line_type"] == "merch" for line in lines),
        "has_download_items": any(line["line_type"] == "download" for line in lines),
        "is_empty": len(items) == 0,
        "checkout_url": reverse("shop:checkout"),
    }
    if cache_key:
        cache.set(cache_key, summary, timeout=cache_ttl)
    return summary
