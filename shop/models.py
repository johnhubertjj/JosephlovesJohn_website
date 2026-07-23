"""Database models for the portfolio shop flow."""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from josephlovesjohn_site.assets import public_asset_url

from .downloads import preview_asset_url


class Product(models.Model):
    """Represent a purchasable music download."""

    class ProductKind(models.TextChoices):
        """Supported storefront product types."""

        SINGLE = "single", "Single"
        BUNDLE = "bundle", "Bundle"
        ALBUM = "album", "Album"

    title = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    artist_name = models.CharField(max_length=180, default="JosephlovesJohn and Jayne Connell")
    meta = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    art_path = models.CharField(max_length=255)
    art_alt = models.CharField(max_length=180, blank=True)
    preview_file_mp3 = models.CharField(max_length=255, blank=True)
    download_file_path = models.CharField(max_length=255)
    product_kind = models.CharField(max_length=20, choices=ProductKind.choices, default=ProductKind.SINGLE)
    price = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("1.00"))
    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    is_reversed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Storefront ordering metadata."""

        ordering = ("sort_order", "id")

    def __str__(self):
        """Return the admin label for the product.

        :returns: Product title.
        :rtype: str
        """
        return self.title

    @property
    def player_id(self):
        """Return the unique front-end player identifier.

        :returns: DOM-safe player ID.
        :rtype: str
        """
        return f"shop-player-{self.slug}"

    @property
    def price_display(self):
        """Return the formatted product price.

        :returns: Human-friendly GBP amount.
        :rtype: str
        """
        return f"£{self.price:.2f}"

    def get_add_to_cart_url(self):
        """Return the cart endpoint for this product.

        :returns: Add-to-cart URL.
        :rtype: str
        """
        return reverse("shop:cart_add", kwargs={"slug": self.slug})

    @property
    def art_url(self):
        """Return the public artwork URL for storefront rendering."""
        return public_asset_url(self.art_path)

    @property
    def preview_mp3_url(self):
        """Return a signed private MP3 preview URL when configured."""
        if not self.preview_file_mp3:
            return ""
        try:
            return preview_asset_url(self.preview_file_mp3)
        except Http404:
            return public_asset_url(self.preview_file_mp3)

    @property
    def download_url(self):
        """Return the public download URL for the product."""
        return public_asset_url(self.download_file_path)

    @property
    def download_asset_paths(self):
        """Return every deliverable file path that should exist for this product."""
        return [self.download_file_path] if self.download_file_path else []


class MerchProduct(models.Model):
    """Represent a merch catalogue entry with a Fourthwall purchase handoff."""

    title = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    subtitle = models.CharField(max_length=180, blank=True)
    description = models.TextField(blank=True)
    product_type = models.CharField(max_length=120, default="Sweatshirt")
    color = models.CharField(max_length=80, default="White")
    technique = models.CharField(max_length=120, blank=True)
    estimated_delivery = models.CharField(max_length=120, blank=True)
    mockup_image_path = models.CharField(max_length=255)
    mockup_alt = models.CharField(max_length=180, blank=True)
    gallery_image_paths = models.JSONField(default=list, blank=True)
    feature_items = models.JSONField(
        default=list,
        blank=True,
        help_text="Short product highlights displayed as a list on the merch page.",
    )
    fourthwall_product_url = models.URLField(
        blank=True,
        help_text=(
            "Public Fourthwall product URL. When set, the merch page sends customers "
            "to Fourthwall to choose a size and complete checkout."
        ),
    )
    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Storefront ordering metadata."""

        ordering = ("sort_order", "id")

    def __str__(self):
        """Return the admin label for the merch product."""
        return self.title

    @property
    def mockup_url(self):
        """Return the public URL for the primary merch mockup."""
        return public_asset_url(self.mockup_image_path)

    @property
    def mockup_image_url(self):
        """Return the public URL for shared order-summary templates."""
        return self.mockup_url

    @property
    def gallery_images(self):
        """Return normalized merch gallery image dictionaries."""
        paths = [self.mockup_image_path, *self.gallery_image_paths]
        images = []
        seen_paths = set()
        for path in paths:
            if not path or path in seen_paths:
                continue
            seen_paths.add(path)
            images.append(
                {
                    "path": path,
                    "url": public_asset_url(path),
                    "alt": self.mockup_alt or self.title,
                }
            )
        return images

    @property
    def price_display(self):
        """Return the lowest active variant price for storefront cards."""
        variant = self.variants.filter(is_active=True).order_by("price", "sort_order", "id").first()
        return variant.price_display if variant is not None else ""


class MerchVariant(models.Model):
    """Represent one purchasable merch size/color variant."""

    product = models.ForeignKey(MerchProduct, on_delete=models.CASCADE, related_name="variants")
    sku = models.CharField(max_length=80, unique=True)
    size = models.CharField(max_length=20)
    color = models.CharField(max_length=80, default="White")
    price = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    printful_variant_id = models.PositiveIntegerField(null=True, blank=True)
    printful_sync_variant_id = models.PositiveIntegerField(null=True, blank=True)
    external_id = models.CharField(max_length=120, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Variant ordering and uniqueness metadata."""

        ordering = ("product__sort_order", "sort_order", "id")
        unique_together = (("product", "size", "color"),)

    def __str__(self):
        """Return an admin-friendly variant label."""
        return f"{self.product.title} - {self.size}"

    @property
    def title(self):
        """Return the reusable item title for shared templates."""
        return self.product.title

    @property
    def artist_name(self):
        """Return the reusable creator label for shared templates."""
        return "JosephlovesJohn"

    @property
    def meta(self):
        """Return the reusable size/color label for shared templates."""
        return f"{self.color} / {self.size}"

    @property
    def price_display(self):
        """Return the formatted variant price."""
        return f"£{self.price:.2f}"

    @property
    def art_url(self):
        """Return the public primary mockup URL for summary rendering."""
        return self.product.mockup_url

    @property
    def art_alt(self):
        """Return the variant image alt text."""
        return self.product.mockup_alt or self.product.title

class CustomerProfile(models.Model):
    """Retain legacy customer-account metadata for historical records."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shop_profile")
    marketing_opt_in = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        """Return an admin-friendly profile label.

        :returns: Profile label.
        :rtype: str
        """
        return self.user.get_username()


class Order(models.Model):
    """Store a completed checkout."""

    class Status(models.TextChoices):
        """Supported demo order statuses."""

        PENDING = "pending", "Pending payment"
        CONFIRMED = "confirmed", "Confirmed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shop_orders",
    )
    full_name = models.CharField(max_length=180)
    email = models.EmailField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED)
    subtotal = models.DecimalField(max_digits=8, decimal_places=2)
    shipping_total = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=8, decimal_places=2)
    notes = models.TextField(blank=True)
    stripe_checkout_session_id = models.CharField(max_length=255, blank=True)
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    confirmation_email_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Newest orders first for admin and order operations."""

        ordering = ("-created_at", "-id")

    def __str__(self):
        """Return the admin label for the order.

        :returns: Readable order label.
        :rtype: str
        """
        return f"Order #{self.pk} - {self.full_name}"

    @property
    def total_display(self):
        """Return the formatted order total.

        :returns: Human-friendly GBP amount.
        :rtype: str
        """
        return f"£{self.total:.2f}"

    @property
    def subtotal_display(self):
        """Return the formatted order subtotal."""
        return f"£{self.subtotal:.2f}"

    @property
    def shipping_total_display(self):
        """Return the formatted shipping total."""
        return f"£{self.shipping_total:.2f}"

    @property
    def is_paid(self):
        """Return whether the order has a confirmed Stripe payment."""

        return self.status == self.Status.CONFIRMED

    @property
    def has_merch_items(self):
        """Return whether this order contains physical merch lines."""
        return self.items.filter(line_type="merch").exists()

    @property
    def has_download_items(self):
        """Return whether this order contains downloadable music lines."""
        return self.items.filter(line_type="download").exists()

    def mark_paid(self, *, payment_intent_id=""):
        """Mark the order as paid after Stripe confirms the checkout session."""

        self.status = self.Status.CONFIRMED
        self.stripe_payment_intent_id = payment_intent_id
        if self.paid_at is None:
            self.paid_at = timezone.now()


class OrderItem(models.Model):
    """Snapshot a purchased product within an order."""

    class LineType(models.TextChoices):
        """Supported order line types."""

        DOWNLOAD = "download", "Download"
        MERCH = "merch", "Merch"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    line_type = models.CharField(max_length=20, choices=LineType.choices, default=LineType.DOWNLOAD)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items", null=True, blank=True)
    merch_product = models.ForeignKey(
        MerchProduct,
        on_delete=models.PROTECT,
        related_name="order_items",
        null=True,
        blank=True,
    )
    merch_variant = models.ForeignKey(
        MerchVariant,
        on_delete=models.PROTECT,
        related_name="order_items",
        null=True,
        blank=True,
    )
    title_snapshot = models.CharField(max_length=180)
    artist_snapshot = models.CharField(max_length=180)
    meta_snapshot = models.CharField(max_length=120, blank=True)
    price_snapshot = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    art_path_snapshot = models.CharField(max_length=255)
    art_alt_snapshot = models.CharField(max_length=180, blank=True)
    download_file_path = models.CharField(max_length=255, blank=True)

    def __str__(self):
        """Return the admin label for the order line.

        :returns: Order line label.
        :rtype: str
        """
        return f"{self.title_snapshot} ({self.order_id})"

    @property
    def price_display(self):
        """Return the formatted line-item price.

        :returns: Human-friendly GBP amount.
        :rtype: str
        """
        return f"£{self.price_snapshot:.2f}"

    @property
    def title(self):
        """Return the reusable item title for shared templates.

        :returns: Snapshot title.
        :rtype: str
        """
        return self.title_snapshot

    @property
    def artist_name(self):
        """Return the reusable artist label for shared templates.

        :returns: Snapshot artist label.
        :rtype: str
        """
        return self.artist_snapshot

    @property
    def meta(self):
        """Return the reusable metadata label for shared templates.

        :returns: Snapshot metadata label.
        :rtype: str
        """
        return self.meta_snapshot

    @property
    def art_path(self):
        """Return the reusable artwork path for shared templates.

        :returns: Snapshot artwork path.
        :rtype: str
        """
        return self.art_path_snapshot

    @property
    def art_alt(self):
        """Return the reusable artwork alt text for shared templates.

        :returns: Snapshot artwork alt text.
        :rtype: str
        """
        return self.art_alt_snapshot

    @property
    def art_url(self):
        """Return the public artwork URL for summary rendering."""
        if not self.art_path_snapshot:
            return ""
        return public_asset_url(self.art_path_snapshot)

    @property
    def download_url(self):
        """Return the protected application download URL for the purchased file."""
        return reverse("shop:download", kwargs={"item_id": self.pk})

    @property
    def download_links(self):
        """Return the available protected download links for this purchased item."""
        if self.line_type != self.LineType.DOWNLOAD or not self.download_file_path:
            return []
        return [{"label": "MP3", "url": self.download_url}]

    def download_file_for_format(self, format_name: str):
        """Return the snapshot path for a requested download format."""
        if self.line_type == self.LineType.DOWNLOAD and format_name == "mp3":
            return self.download_file_path
        return ""


class PrintfulFulfillment(models.Model):
    """Track a Printful fulfillment request for one physical order item."""

    class Status(models.TextChoices):
        """Supported Printful fulfillment states."""

        PENDING = "pending", "Pending"
        SUBMITTED = "submitted", "Submitted to Printful"
        CONFIRMED = "confirmed", "Confirmed by Printful"
        FAILED = "failed", "Failed"
        CANCELED = "canceled", "Canceled"

    order_item = models.OneToOneField(OrderItem, on_delete=models.CASCADE, related_name="printful_fulfillment")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    printful_order_id = models.CharField(max_length=80, blank=True)
    printful_order_external_id = models.CharField(max_length=120, blank=True)
    sync_variant_id = models.PositiveIntegerField(null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    request_payload = models.JSONField(default=dict, blank=True)
    response_payload = models.JSONField(default=dict, blank=True)
    last_error = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Newest fulfillment records last inside admin inlines."""

        ordering = ("created_at", "id")

    def __str__(self):
        """Return the admin label for a Printful fulfillment row."""
        return f"Printful fulfillment for item #{self.order_item_id}"
