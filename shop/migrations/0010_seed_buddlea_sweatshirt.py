from decimal import Decimal

from django.db import migrations

SIZES = ["2XS", "XS", "S", "M", "L", "XL", "2XL", "3XL", "4XL", "5XL", "6XL"]


def seed_buddlea_sweatshirt(apps, schema_editor):
    MerchProduct = apps.get_model("shop", "MerchProduct")
    MerchVariant = apps.get_model("shop", "MerchVariant")

    product, _ = MerchProduct.objects.update_or_create(
        slug="buddlea-unisex-sweatshirt",
        defaults={
            "title": "Buddlea Unisex Sweatshirt",
            "subtitle": "All-Over Print Recycled Unisex Sweatshirt",
            "description": (
                "A soft recycled unisex sweatshirt with the Buddlea artwork printed on a white base. "
                "The brushed fleece inside gives it an easy, comfortable feel for everyday wear."
            ),
            "product_type": "Sweatshirt",
            "color": "White",
            "technique": "All-over synthetic print",
            "estimated_delivery": "Estimated UK delivery: 8-9 days",
            "mockup_image_path": "shop/images/merch/buddlea-sweatshirt-front-brick.png",
            "mockup_alt": "Buddlea artwork printed on a white unisex sweatshirt",
            "gallery_image_paths": [
                "shop/images/merch/buddlea-sweatshirt-front-flat.png",
                "shop/images/merch/buddlea-sweatshirt-front-dark.png",
                "shop/images/merch/buddlea-sweatshirt-side.png",
                "shop/images/merch/buddlea-sweatshirt-back.png",
            ],
            "sort_order": 0,
            "is_published": True,
        },
    )

    for sort_order, size in enumerate(SIZES):
        MerchVariant.objects.update_or_create(
            sku=f"BUDDLEA-SWEAT-WHITE-{size}",
            defaults={
                "product": product,
                "size": size,
                "color": "White",
                "price": Decimal("55.00"),
                "sort_order": sort_order,
                "is_active": True,
            },
        )


def remove_buddlea_sweatshirt(apps, schema_editor):
    MerchProduct = apps.get_model("shop", "MerchProduct")
    MerchProduct.objects.filter(slug="buddlea-unisex-sweatshirt").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("shop", "0009_merchproduct_order_shipping_total_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_buddlea_sweatshirt, remove_buddlea_sweatshirt),
    ]
