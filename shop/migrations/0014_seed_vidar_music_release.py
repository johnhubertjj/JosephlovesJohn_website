"""Add the Vidar music release to the direct-download catalogue."""

from decimal import Decimal

from django.db import migrations

VIDAR_SLUG = "vidar"
VIDAR_ART_PATH = "images/album_art/vidar-cover.webp"
VIDAR_AUDIO_PATH = "audio/vidar-main-mix-ams-master-2026.mp3"


def seed_vidar_release(apps, schema_editor):
    """Create or refresh the Vidar direct-download product."""
    Product = apps.get_model("shop", "Product")
    Product.objects.update_or_create(
        slug=VIDAR_SLUG,
        defaults={
            "title": "Vidar",
            "artist_name": "JosephlovesJohn",
            "meta": "Single",
            "description": "The original main mix of Vidar by JosephlovesJohn.",
            "art_path": VIDAR_ART_PATH,
            "art_alt": "Vidar cover artwork with a wolf in a purple and red-lit cathedral",
            "preview_file_mp3": VIDAR_AUDIO_PATH,
            "download_file_path": VIDAR_AUDIO_PATH,
            "product_kind": "single",
            "price": Decimal("1.00"),
            "sort_order": 0,
            "is_published": True,
            "is_reversed": True,
        },
    )


def remove_vidar_release(apps, schema_editor):
    """Remove the seeded release without deleting a later customized product."""
    Product = apps.get_model("shop", "Product")
    Product.objects.filter(
        slug=VIDAR_SLUG,
        art_path=VIDAR_ART_PATH,
        download_file_path=VIDAR_AUDIO_PATH,
    ).delete()


class Migration(migrations.Migration):
    """Seed the Vidar release after the current shop catalogue migrations."""

    dependencies = [
        ("shop", "0013_merchproduct_feature_items_seed_vidar"),
    ]

    operations = [
        migrations.RunPython(seed_vidar_release, remove_vidar_release),
    ]
