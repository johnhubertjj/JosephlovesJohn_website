from django.db import migrations


FOURTHWALL_SHOP_URL = "https://josephlovesjohn-shop.fourthwall.com/en-gbp"


def remove_shop_from_primary_nav(apps, schema_editor):
    PrimaryNavItem = apps.get_model("main_site", "PrimaryNavItem")
    PrimaryNavItem.objects.filter(href=FOURTHWALL_SHOP_URL).delete()


def restore_shop_to_primary_nav(apps, schema_editor):
    PrimaryNavItem = apps.get_model("main_site", "PrimaryNavItem")
    PrimaryNavItem.objects.get_or_create(
        href=FOURTHWALL_SHOP_URL,
        defaults={"label": "Shop", "sort_order": 2, "is_active": True},
    )


class Migration(migrations.Migration):
    dependencies = [
        ("main_site", "0008_replace_merch_nav_with_shop_link"),
    ]

    operations = [
        migrations.RunPython(remove_shop_from_primary_nav, restore_shop_to_primary_nav),
    ]
