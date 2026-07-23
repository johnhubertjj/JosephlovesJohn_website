from django.db import migrations


FOURTHWALL_SHOP_URL = "https://josephlovesjohn-shop.fourthwall.com/en-gbp"


def replace_merch_nav_with_shop_link(apps, schema_editor):
    PrimaryNavItem = apps.get_model("main_site", "PrimaryNavItem")
    updated = PrimaryNavItem.objects.filter(href="#merch").update(
        label="Shop",
        href=FOURTHWALL_SHOP_URL,
        is_active=True,
    )
    if updated:
        return

    PrimaryNavItem.objects.get_or_create(
        href=FOURTHWALL_SHOP_URL,
        defaults={"label": "Shop", "sort_order": 2, "is_active": True},
    )


def restore_merch_nav(apps, schema_editor):
    PrimaryNavItem = apps.get_model("main_site", "PrimaryNavItem")
    PrimaryNavItem.objects.filter(
        href=FOURTHWALL_SHOP_URL,
        label="Shop",
    ).update(label="Merch", href="#merch")


class Migration(migrations.Migration):
    dependencies = [
        ("main_site", "0007_add_merch_nav_item"),
    ]

    operations = [
        migrations.RunPython(replace_merch_nav_with_shop_link, restore_merch_nav),
    ]
