"""Admin configuration for the shop models."""

from django.contrib import admin

from .models import CustomerProfile, MerchProduct, MerchVariant, Order, OrderItem, PrintfulFulfillment, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Manage storefront products in Django admin."""

    list_display = ("title", "product_kind", "price", "sort_order", "is_published")
    list_editable = ("sort_order", "is_published")
    list_filter = ("product_kind", "is_published")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "artist_name")
    ordering = ("sort_order", "id")


class MerchVariantInline(admin.TabularInline):
    """Edit merch variants inline on merch products."""

    model = MerchVariant
    extra = 0
    fields = (
        "size",
        "color",
        "sku",
        "price",
        "printful_variant_id",
        "printful_sync_variant_id",
        "sort_order",
        "is_active",
    )


@admin.register(MerchProduct)
class MerchProductAdmin(admin.ModelAdmin):
    """Manage the merch catalogue and its Fourthwall purchase links."""

    list_display = (
        "title",
        "product_type",
        "color",
        "fourthwall_linked",
        "sort_order",
        "is_published",
    )
    list_editable = ("sort_order", "is_published")
    list_filter = ("product_type", "color", "is_published")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "subtitle", "description")
    ordering = ("sort_order", "id")
    @admin.display(boolean=True, description="Fourthwall link")
    def fourthwall_linked(self, product):
        """Show whether customers can currently reach a Fourthwall checkout."""
        return bool(product.fourthwall_product_url)


@admin.register(MerchVariant)
class MerchVariantAdmin(admin.ModelAdmin):
    """Manage individual merch variants."""

    list_display = (
        "product",
        "size",
        "color",
        "sku",
        "price",
        "printful_variant_id",
        "printful_sync_variant_id",
        "sort_order",
        "is_active",
    )
    list_filter = ("product", "color", "is_active")
    list_editable = ("price", "sort_order", "is_active")
    search_fields = ("product__title", "sku", "external_id")
    ordering = ("product__sort_order", "sort_order", "id")


class PrintfulFulfillmentInline(admin.StackedInline):
    """Show Printful fulfillment metadata inline on order items."""

    model = PrintfulFulfillment
    extra = 0
    readonly_fields = ("created_at", "updated_at")


class OrderItemInline(admin.TabularInline):
    """Show purchased lines inline on the order admin page."""

    model = OrderItem
    extra = 0
    readonly_fields = (
        "product",
        "merch_product",
        "merch_variant",
        "line_type",
        "title_snapshot",
        "artist_snapshot",
        "price_snapshot",
        "quantity",
        "download_file_path",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Inspect completed demo orders."""

    list_display = (
        "id",
        "full_name",
        "email",
        "status",
        "subtotal",
        "shipping_total",
        "total",
        "confirmation_email_sent_at",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("full_name", "email")
    readonly_fields = (
        "user",
        "full_name",
        "email",
        "status",
        "subtotal",
        "shipping_total",
        "total",
        "notes",
        "confirmation_email_sent_at",
        "created_at",
    )
    inlines = (OrderItemInline,)


@admin.register(PrintfulFulfillment)
class PrintfulFulfillmentAdmin(admin.ModelAdmin):
    """Inspect Printful fulfillment status for merch order items."""

    list_display = ("order_item", "status", "sync_variant_id", "printful_order_id", "submitted_at", "updated_at")
    list_filter = ("status", "created_at", "updated_at")
    search_fields = ("order_item__title_snapshot", "printful_order_id", "printful_order_external_id")
    readonly_fields = ("created_at", "updated_at")


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    """Inspect legacy customer-account metadata retained for historical records."""

    list_display = ("user", "marketing_opt_in", "updated_at")
    search_fields = ("user__username", "user__email")
