from django.db import migrations, models

VIDAR_URL = "https://josephlovesjohn-shop.fourthwall.com/en-gbp/products/vidar-t-shirt"

BUDDLEA_FEATURES = [
    "Soft cotton-feel face with brushed fleece inside",
    "Recycled polyester blend with elastane for stretch",
    "Unisex fit, printed, cut, and hand-sewn to order",
    "Sizes, availability, delivery, and returns are confirmed on Fourthwall",
]

VIDAR_FEATURES = [
    "Solid colours use 100% Airlume combed and ring-spun cotton",
    "Lightweight 4.2 oz fabric with a regular fit",
    "Unisex sizing, with colour-dependent sizes from XS to 5XL",
    "Sizes, availability, delivery, and returns are confirmed on Fourthwall",
]

VIDAR_GALLERY = [
    "shop/images/merch/vidar-t-shirt-back-flat.webp",
    "shop/images/merch/vidar-t-shirt-front-model.webp",
    "shop/images/merch/vidar-t-shirt-back-model.webp",
    "shop/images/merch/vidar-t-shirt-front-angle.webp",
    "shop/images/merch/vidar-t-shirt-back-angle.webp",
]


def seed_vidar_product(apps, schema_editor):
    MerchProduct = apps.get_model("shop", "MerchProduct")
    MerchProduct.objects.filter(slug="buddlea-unisex-sweatshirt").update(
        feature_items=BUDDLEA_FEATURES,
        sort_order=10,
    )
    MerchProduct.objects.update_or_create(
        slug="vidar-t-shirt",
        defaults={
            "title": "Vidar T-shirt",
            "subtitle": "Lightweight unisex cotton T-shirt",
            "description": (
                "A lightweight, regular-fit unisex T-shirt featuring the Vidar artwork: "
                "a small heart detail on the front and the full purple-lit image on the back."
            ),
            "product_type": "T-shirt",
            "color": "Black, Team Purple, or Oxblood Black",
            "technique": "Printed to order",
            "estimated_delivery": "",
            "mockup_image_path": "shop/images/merch/vidar-t-shirt-front-flat.webp",
            "mockup_alt": "Black Vidar unisex T-shirt showing its front or back artwork",
            "gallery_image_paths": VIDAR_GALLERY,
            "feature_items": VIDAR_FEATURES,
            "fourthwall_product_url": VIDAR_URL,
            "sort_order": 0,
            "is_published": True,
        },
    )


def remove_vidar_product(apps, schema_editor):
    MerchProduct = apps.get_model("shop", "MerchProduct")
    MerchProduct.objects.filter(slug="vidar-t-shirt", fourthwall_product_url=VIDAR_URL).delete()
    MerchProduct.objects.filter(slug="buddlea-unisex-sweatshirt").update(
        feature_items=[],
        sort_order=0,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("shop", "0012_merchproduct_fourthwall_product_url"),
    ]

    operations = [
        migrations.AddField(
            model_name="merchproduct",
            name="feature_items",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text="Short product highlights displayed as a list on the merch page.",
            ),
        ),
        migrations.RunPython(seed_vidar_product, remove_vidar_product),
    ]
