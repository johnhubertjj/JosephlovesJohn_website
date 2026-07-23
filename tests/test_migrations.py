"""Regression tests for the gallery seed and normalization migrations."""

from decimal import Decimal
from importlib import import_module

import pytest
from django.apps import apps as django_apps
from main_site.models import AlbumArt, AnimationAsset, GigPhoto, HeaderSocialLink, PrimaryNavItem
from shop.models import Product

migration_0001 = import_module("main_site.migrations.0001_initial")
migration_0002 = import_module("main_site.migrations.0002_normalize_gig_photo_titles")
migration_0003 = import_module("main_site.migrations.0003_albumart_animationasset_alter_gigphoto_options_and_more")
migration_0004 = import_module("main_site.migrations.0004_headersociallink_primarynavitem")
migration_0005 = import_module("main_site.migrations.0005_spotify_social_link")
migration_0006 = import_module("main_site.migrations.0006_promote_bristol_folk_house_photo_10")
migration_0009 = import_module("main_site.migrations.0009_move_shop_link_to_top_nav")
shop_migration_0002 = import_module("shop.migrations.0002_seed_music_products")
shop_migration_0014 = import_module("shop.migrations.0014_seed_vidar_music_release")

pytestmark = [pytest.mark.django_db, pytest.mark.integration]



def test_seed_gig_photos_populates_defaults_once() -> None:
    """The initial gallery seed should populate the default rows without duplicating them."""
    GigPhoto.objects.all().delete()

    migration_0001.seed_gig_photos(django_apps, None)
    first_pass_titles = list(GigPhoto.objects.order_by("sort_order").values_list("title", flat=True))

    migration_0001.seed_gig_photos(django_apps, None)

    assert GigPhoto.objects.count() == 12
    assert first_pass_titles[0] == "Sofa Session 01"
    assert first_pass_titles[-1] == "Bristol Folk House 31 03 2026 - 9"
    assert list(GigPhoto.objects.order_by("sort_order").values_list("title", flat=True)) == first_pass_titles



def test_normalize_titles_updates_seeded_gallery_labels() -> None:
    """The title-normalization migration should collapse seeded titles to display labels."""
    GigPhoto.objects.all().delete()
    GigPhoto.objects.create(
        title="Sofa Session 03",
        image_path="images/gig_photos/sofa_photos3.jpeg",
        thumbnail_path="images/gig_photos/sofa_photos3.jpeg",
        alt_text="Sofa alt",
        sort_order=10,
    )
    GigPhoto.objects.create(
        title="Bristol Folk House 31 03 2026 - 4",
        image_path="images/gig_photos/Bristol_folk_house_31_03_2026_4.jpeg",
        thumbnail_path="images/gig_photos/thumbs/Bristol_folk_house_31_03_2026_4_thumb.jpg",
        alt_text="Bristol alt",
        sort_order=20,
    )
    GigPhoto.objects.create(
        title="Leave Alone",
        image_path="images/gig_photos/custom.jpg",
        thumbnail_path="",
        alt_text="Custom alt",
        sort_order=30,
    )

    migration_0002.normalize_titles(django_apps, None)

    titles = list(GigPhoto.objects.order_by("sort_order").values_list("title", flat=True))
    assert titles == [
        "Sofa Session",
        "Bristol Folk House 31 03 2026",
        "Leave Alone",
    ]


def test_shop_seed_music_products_populates_catalog_once() -> None:
    """The shop seed migration should upsert the demo music products without duplicates."""
    Product.objects.all().delete()

    shop_migration_0002.seed_music_products(django_apps, None)
    first_pass = list(Product.objects.order_by("sort_order").values_list("slug", flat=True))

    shop_migration_0002.seed_music_products(django_apps, None)

    assert first_pass == ["dark-and-light-artist-version", "dark-and-light-instrumental"]
    assert list(Product.objects.order_by("sort_order").values_list("slug", flat=True)) == first_pass


def test_seed_vidar_release_populates_catalog_once() -> None:
    """The Vidar migration should upsert one published direct-download release."""
    Product.objects.filter(slug="vidar").delete()

    shop_migration_0014.seed_vidar_release(django_apps, None)
    shop_migration_0014.seed_vidar_release(django_apps, None)

    vidar = Product.objects.get(slug="vidar")
    assert Product.objects.filter(slug="vidar").count() == 1
    assert vidar.title == "Vidar"
    assert vidar.artist_name == "JosephlovesJohn"
    assert vidar.art_path == "images/album_art/vidar-cover.webp"
    assert vidar.preview_file_mp3 == "audio/vidar-main-mix-ams-master-2026.mp3"
    assert vidar.download_file_path == "audio/vidar-main-mix-ams-master-2026.mp3"
    assert vidar.price == Decimal("1.00")
    assert vidar.sort_order == 0
    assert vidar.is_published is True


def test_sort_order_normalization_rewrites_gig_photos_to_zero_based_values() -> None:
    """The 0003 migration should normalize legacy 10/20/30 sort orders."""
    GigPhoto.objects.all().delete()
    GigPhoto.objects.create(title="Third", image_path="three.jpg", sort_order=30)
    GigPhoto.objects.create(title="First", image_path="one.jpg", sort_order=10)
    GigPhoto.objects.create(title="Second", image_path="two.jpg", sort_order=20)

    migration_0003.renumber_gig_photo_sort_orders(django_apps, None)

    assert list(GigPhoto.objects.order_by("sort_order").values_list("sort_order", flat=True)) == [0, 1, 2]


def test_seed_album_art_and_animation_assets_populates_defaults_once() -> None:
    """The 0003 migration should seed the new artwork tables without duplicates."""
    AlbumArt.objects.all().delete()
    AnimationAsset.objects.all().delete()

    migration_0003.seed_album_art_and_animation_assets(django_apps, None)
    first_album_titles = list(AlbumArt.objects.order_by("sort_order").values_list("title", flat=True))
    first_animation_titles = list(AnimationAsset.objects.order_by("sort_order").values_list("title", flat=True))

    migration_0003.seed_album_art_and_animation_assets(django_apps, None)

    assert first_album_titles == [
        "Dark and Light - Artist Cover",
        "Dark and Light - Instrumental Artwork",
        "Current Artist Profile",
    ]
    assert first_animation_titles == [
        "Symbol Animation",
        "Buddlea Animation",
    ]
    assert list(AlbumArt.objects.order_by("sort_order").values_list("title", flat=True)) == first_album_titles
    assert list(AnimationAsset.objects.order_by("sort_order").values_list("title", flat=True)) == first_animation_titles


def test_seed_header_and_nav_items_populates_defaults_once() -> None:
    """The 0004 migration should seed the new header and nav tables without duplicates."""
    HeaderSocialLink.objects.all().delete()
    PrimaryNavItem.objects.all().delete()

    migration_0004.seed_header_and_nav_items(django_apps, None)
    first_social_labels = list(HeaderSocialLink.objects.order_by("sort_order").values_list("label", flat=True))
    first_nav_labels = list(PrimaryNavItem.objects.order_by("sort_order").values_list("label", flat=True))

    migration_0004.seed_header_and_nav_items(django_apps, None)

    assert first_social_labels == [
        "Bandcamp",
        "Instagram",
        "YouTube",
        "Amazon Music",
        "Apple Music",
        "TikTok",
    ]
    assert first_nav_labels == ["Intro", "Music", "Art", "Contact"]


def test_move_shop_link_to_top_nav_removes_and_restores_database_item() -> None:
    """The top-level Shop link should no longer be duplicated in the lower navigation."""
    PrimaryNavItem.objects.all().delete()
    PrimaryNavItem.objects.create(
        label="Shop",
        href=migration_0009.FOURTHWALL_SHOP_URL,
        sort_order=2,
        is_active=True,
    )

    migration_0009.remove_shop_from_primary_nav(django_apps, None)

    assert not PrimaryNavItem.objects.filter(href=migration_0009.FOURTHWALL_SHOP_URL).exists()

    migration_0009.restore_shop_to_primary_nav(django_apps, None)

    restored = PrimaryNavItem.objects.get(href=migration_0009.FOURTHWALL_SHOP_URL)
    assert restored.label == "Shop"
    assert restored.sort_order == 2
    assert restored.is_active is True


def test_promote_bristol_photo_10_makes_it_the_first_gig_photo() -> None:
    """The new migration should place the requested Bristol image at the top."""
    GigPhoto.objects.all().delete()
    migration_0001.seed_gig_photos(django_apps, None)
    migration_0002.normalize_titles(django_apps, None)
    migration_0003.renumber_gig_photo_sort_orders(django_apps, None)

    migration_0006.promote_bristol_photo_10(django_apps, None)

    photos = list(GigPhoto.objects.order_by("sort_order", "id").values("image_path", "sort_order"))
    assert photos[0]["image_path"] == "images/gig_photos/Bristol_folk_house_31_03_2026_10.jpeg"
    assert photos[0]["sort_order"] == 0
    assert len(photos) == 13


def test_spotify_seed_migration_inserts_second_social_link() -> None:
    """The 0005 migration should add Spotify immediately after Bandcamp."""
    HeaderSocialLink.objects.all().delete()

    migration_0004.seed_header_and_nav_items(django_apps, None)
    migration_0005.add_spotify_social_link(django_apps, None)

    assert list(HeaderSocialLink.objects.order_by("sort_order").values_list("label", flat=True)) == [
        "Bandcamp",
        "Spotify",
        "Instagram",
        "YouTube",
        "Amazon Music",
        "Apple Music",
        "TikTok",
    ]
