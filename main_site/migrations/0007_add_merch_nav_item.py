from django.db import migrations, models


def add_merch_nav_item(apps, schema_editor):
    PrimaryNavItem = apps.get_model("main_site", "PrimaryNavItem")
    if PrimaryNavItem.objects.filter(href="#merch").exists():
        return

    PrimaryNavItem.objects.filter(href__in=["#art", "#contact"], sort_order__gte=2).update(
        sort_order=models.F("sort_order") + 1
    )
    PrimaryNavItem.objects.create(label="Merch", href="#merch", sort_order=2, is_active=True)


def remove_merch_nav_item(apps, schema_editor):
    PrimaryNavItem = apps.get_model("main_site", "PrimaryNavItem")
    PrimaryNavItem.objects.filter(href="#merch", label="Merch").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("main_site", "0006_promote_bristol_folk_house_photo_10"),
    ]

    operations = [
        migrations.RunPython(add_merch_nav_item, remove_merch_nav_item),
    ]
