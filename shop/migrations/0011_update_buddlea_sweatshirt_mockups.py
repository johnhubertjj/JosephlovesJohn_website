from django.db import migrations


PRIMARY_MOCKUP = "shop/images/merch/buddlea-sweatshirt-front.jpg"

GALLERY_MOCKUPS = [
    "shop/images/merch/buddlea-sweatshirt-front-model-smile.jpg",
    "shop/images/merch/buddlea-sweatshirt-front-flatlay.jpg",
    "shop/images/merch/buddlea-sweatshirt-front-flat.jpg",
    "shop/images/merch/buddlea-sweatshirt-left-front.jpg",
    "shop/images/merch/buddlea-sweatshirt-left-front-model.jpg",
    "shop/images/merch/buddlea-sweatshirt-right-front.jpg",
    "shop/images/merch/buddlea-sweatshirt-back.jpg",
    "shop/images/merch/buddlea-sweatshirt-back-flatlay.jpg",
]


def update_buddlea_mockups(apps, schema_editor):
    MerchProduct = apps.get_model("shop", "MerchProduct")
    MerchProduct.objects.filter(slug="buddlea-unisex-sweatshirt").update(
        mockup_image_path=PRIMARY_MOCKUP,
        gallery_image_paths=GALLERY_MOCKUPS,
    )


def restore_buddlea_mockups(apps, schema_editor):
    MerchProduct = apps.get_model("shop", "MerchProduct")
    MerchProduct.objects.filter(slug="buddlea-unisex-sweatshirt").update(
        mockup_image_path="shop/images/merch/buddlea-sweatshirt-front-brick.png",
        gallery_image_paths=[
            "shop/images/merch/buddlea-sweatshirt-front-flat.png",
            "shop/images/merch/buddlea-sweatshirt-front-dark.png",
            "shop/images/merch/buddlea-sweatshirt-side.png",
            "shop/images/merch/buddlea-sweatshirt-back.png",
        ],
    )


class Migration(migrations.Migration):
    dependencies = [
        ("shop", "0010_seed_buddlea_sweatshirt"),
    ]

    operations = [
        migrations.RunPython(update_buddlea_mockups, restore_buddlea_mockups),
    ]
