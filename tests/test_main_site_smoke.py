"""Smoke tests for the rendered main-site pages and assets."""

import pytest
from django.urls import reverse
from main_site import site_data
from main_site.models import AlbumArt, GigPhoto, HeaderSocialLink, PrimaryNavItem
from shop.models import MerchProduct, Product

pytestmark = [pytest.mark.django_db, pytest.mark.smoke]


def test_homepage_smoke_renders_layout_navigation_and_social_links(client) -> None:
    """The main site homepage should render the shared shell and navigation."""
    response = client.get(reverse("main_site:main"))
    body = response.content.decode()

    assert response.status_code == 200
    for fragment in (
        'id="top-nav"',
        'id="header"',
        'id="main"',
        'id="footer"',
        'rel="icon"',
        'meta name="description"',
        'rel="canonical"',
        'data-cookie-banner',
        'data-cookie-essential-only',
        'data-cookie-accept-all',
        'id="music-share-modal"',
        'id="music-cart-modal"',
        'id="floating-cart-button"',
        'id="art-lightbox"',
    ):
        assert fragment in body

    for route_name in ("main_site:privacy", "main_site:cookies", "main_site:terms", "main_site:refunds"):
        assert f'href="{reverse(route_name)}"' in body

    assert 'data-cookie-manage' in body

    mastering_link = 'data-mastering-link="true"'
    shop_link = (
        '<a href="https://shop.josephlovesjohn.com/" '
        'data-shop-link="true">Shop</a>'
    )
    assert shop_link in body
    assert body.index(mastering_link) < body.index(shop_link)
    assert '<a href="#merch">Merch</a>' not in body
    assert all(item["label"] != "Shop" for item in response.context["primary_nav_items"])

    for item in response.context["primary_nav_items"]:
        assert item["label"] in body
        assert f'href="{item["href"]}"' in body

    for link in response.context["header_social_links"]:
        assert link["label"] in body
        assert f'href="{link["href"]}"' in body

    assert '/static/images/jlovesj_symbol-my_version3.png' in body
    assert 'rel="apple-touch-icon"' in body
    assert 'sizes="192x192"' in body
    assert 'content="JosephlovesJohn | Independent Music and Art in Bristol"' in body
    assert 'href="http://127.0.0.1:8000/"' in body
    assert 'application/ld+json' in body
    assert '"@type":"Person"' in body


def test_homepage_renders_facebook_domain_verification_in_head(client) -> None:
    """Meta's domain verification tag must remain in the homepage head."""
    response = client.get(reverse("main_site:main"))
    body = response.content.decode()
    head = body.split("</head>", maxsplit=1)[0]
    verification_tag = (
        '<meta name="facebook-domain-verification" '
        'content="pzr1yd4eirrzddgqm1m947kexi45p3s" />'
    )

    assert response.status_code == 200
    assert verification_tag in head
    assert body.count(verification_tag) == 1


def test_intro_page_smoke_renders_signup_and_mastering_cta(client) -> None:
    """The intro route should expose the delayed signup form gate without the homepage top navigation."""
    response = client.get(reverse("main_site:intro"))
    body = response.content.decode()

    assert response.status_code == 200
    assert 'id="top-nav"' not in body
    assert 'data-mastering-link="true"' not in body
    assert 'data-shop-link="true"' not in body
    assert 'aria-label="Sign up for updates"' in body
    assert 'data-signup-root' in body
    assert 'data-kit-src="https://josephlovesjohn.kit.com/408ee57c19/index.js"' in body
    assert 'data-signup-gate' in body
    assert "Open signup form" in body
    assert 'href="https://josephlovesjohn.kit.com/408ee57c19"' in body


@pytest.mark.parametrize("route_name", ("main_site:music", "main_site:merch", "main_site:art", "main_site:contact"))
def test_section_routes_do_not_render_homepage_top_navigation(client, route_name) -> None:
    """The Mastering and Shop top navigation should only render on the main screen."""
    response = client.get(reverse(route_name))
    body = response.content.decode()

    assert response.status_code == 200
    assert 'id="top-nav"' not in body
    assert 'data-mastering-link="true"' not in body
    assert 'data-shop-link="true"' not in body


def test_music_page_smoke_renders_all_published_tracks_and_share_controls(client) -> None:
    """The music route should render one player row and share trigger per track."""
    response = client.get(reverse("main_site:music"))
    body = response.content.decode()

    expected_items = list(Product.objects.filter(is_published=True).order_by("sort_order", "id"))

    assert response.status_code == 200
    assert len(response.context["music_items"]) == len(expected_items)
    assert body.count("music-library-item") == len(expected_items)
    assert body.count("music-share-trigger") == len(expected_items)
    assert body.count("music-buy-trigger") == len(expected_items)
    assert body.count("music-player-frame") == len(expected_items)
    assert 'data-music-auth-entry' not in body
    assert "/shop/login/" not in body
    assert "/shop/register/" not in body
    assert "/shop/account/" not in body

    for item in expected_items:
        assert item.title in body
        assert item.meta in body


def test_merch_page_smoke_renders_seeded_sweatshirt_and_purchase_controls(client) -> None:
    """The merch route should hand purchasing off to the configured Fourthwall page."""
    fourthwall_url = "https://josephlovesjohn-shop.fourthwall.com/products/buddlea-sweatshirt"
    for product in MerchProduct.objects.filter(is_published=True):
        product.fourthwall_product_url = fourthwall_url
        product.save(update_fields=["fourthwall_product_url"])

    response = client.get(reverse("main_site:merch"))
    body = response.content.decode()

    expected_items = list(MerchProduct.objects.filter(is_published=True).order_by("sort_order", "id"))
    expected_gallery_count = sum(len(product.gallery_images) for product in expected_items)

    assert response.status_code == 200
    assert len(response.context["merch_items"]) == len(expected_items)
    assert "Buddlea Unisex Sweatshirt" in body
    assert "buddlea-sweatshirt-front.jpg" in body
    assert "Print-on-demand" not in body
    assert body.count("merch-product") >= len(expected_items)
    assert body.count("data-merch-gallery-thumb") == expected_gallery_count
    assert body.count("data-merch-fourthwall-link") == len(expected_items)
    assert fourthwall_url in body
    assert "Choose size &amp; buy" in body
    assert "Add to basket" not in body
    assert "data-merch-size-select" not in body
    assert "/shop/cart/add/merch/" not in body


def test_merch_page_disables_purchase_when_fourthwall_link_is_missing(client) -> None:
    """A product without a Fourthwall URL must not fall back to local checkout."""
    for product in MerchProduct.objects.filter(is_published=True):
        product.fourthwall_product_url = ""
        product.save(update_fields=["fourthwall_product_url"])

    response = client.get(reverse("main_site:merch"))
    body = response.content.decode()

    assert response.status_code == 200
    assert "Shop opening soon" in body
    assert "data-merch-fourthwall-link" not in body
    assert "/shop/cart/add/merch/" not in body


def test_merch_page_renders_vidar_with_gbp_fourthwall_link(client) -> None:
    """The Vidar card should match the live product and use its UK-currency route."""
    response = client.get(reverse("main_site:merch"))
    body = response.content.decode()

    assert response.status_code == 200
    assert "Vidar T-shirt" in body
    assert "Lightweight unisex cotton T-shirt" in body
    assert "vidar-t-shirt-front-flat.webp" in body
    assert "vidar-t-shirt-back-flat.webp" in body
    assert "Black, Team Purple, or Oxblood Black" in body
    assert "https://josephlovesjohn-shop.fourthwall.com/en-gbp/products/vidar-t-shirt" in body


def test_art_page_smoke_renders_split_gallery_and_lightbox_triggers(client) -> None:
    """The art route should render both gallery blocks and image lightbox triggers."""
    response = client.get(reverse("main_site:art"))
    body = response.content.decode()

    expected_lightbox_items = len(response.context["gig_photo_items"]) + sum(
        1 for item in response.context["album_art_items"] if item["kind"] == "image"
    )

    assert response.status_code == 200
    assert "Gig Photos" in body
    assert "Album &amp; Assorted Artwork" in body
    assert "picturemover" in body
    assert body.count('data-art-lightbox="image"') == expected_lightbox_items
    assert 'aria-label="Expanded artwork"' in body


def test_contact_page_smoke_renders_labeled_form_controls(client) -> None:
    """The contact route should render a labeled message form."""
    response = client.get(reverse("main_site:contact"))
    body = response.content.decode()

    assert response.status_code == 200
    for label in ("Name", "Email", "Message", "Send Message", "Reset"):
        assert label in body

    for field_id in ("name", "email", "message"):
        assert f'id="{field_id}"' in body

    assert 'href="https://ig.me/m/josephlovesjohn_music"' in body
    assert 'href="https://www.tiktok.com/@joseph_loves_john"' in body
    assert body.count('target="_blank"') >= 2
    assert body.count('rel="noopener noreferrer"') >= 2


def test_music_page_smoke_renders_route_specific_metadata(client) -> None:
    """The music route should expose its own SEO title, description, and canonical URL."""
    response = client.get(reverse("main_site:music"))
    body = response.content.decode()

    assert response.status_code == 200
    assert "<title>Music | JosephlovesJohn Downloads and Listening</title>" in body
    assert "Listen to JosephlovesJohn tracks, preview new releases, and buy direct MP3 downloads" in body
    assert 'href="http://127.0.0.1:8000/music/"' in body
    assert '"@type":"ItemList"' in body
    assert '"@type":"MusicRecording"' in body


def test_smoke_database_backed_assets_exist_on_disk_with_mock_media(create_static_asset) -> None:
    """DB-backed asset checks should work against synthetic static media in CI."""
    Product.objects.all().delete()
    GigPhoto.objects.all().delete()
    AlbumArt.objects.all().delete()
    HeaderSocialLink.objects.all().delete()
    PrimaryNavItem.objects.all().delete()

    product = Product.objects.create(
        title="Mock Song",
        slug="mock-song",
        meta="Single",
        art_path=create_static_asset("images/album_art/mock-song-cover.jpg"),
        art_alt="Mock cover art",
        preview_file_mp3=create_static_asset("audio/mock-song.mp3"),
        download_file_path="audio/mock-song.mp3",
        sort_order=0,
        is_published=True,
    )
    gig_photo = GigPhoto.objects.create(
        title="Mock Gig",
        image_path=create_static_asset("images/gig_photos/mock-gig.jpeg"),
        thumbnail_path=create_static_asset("images/gig_photos/thumbs/mock-gig-thumb.jpg"),
        alt_text="Mock gig photo",
    )
    album_art = AlbumArt.objects.create(
        title="Mock Gallery Art",
        image_path=create_static_asset("images/album_art/mock-gallery-art.gif"),
        alt_text="Mock gallery artwork",
        featured=True,
    )

    items = site_data.get_music_library_items()
    gig_items = site_data.get_gig_photo_items()
    album_items = site_data.get_album_art_items()

    assert items[0]["title"] == product.title
    assert site_data.static_file_exists(items[0]["art_path"])
    assert site_data.static_file_exists(items[0]["file_mp3"])

    assert gig_items[0]["title"] == gig_photo.title
    assert site_data.static_file_exists(gig_items[0]["image_path"])
    assert site_data.static_file_exists(gig_items[0]["thumbnail_path"])

    assert album_items[0]["caption"] == album_art.title
    assert site_data.static_file_exists(album_items[0]["path"])
