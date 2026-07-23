"""Black-box route tests for the main site."""

import pytest
from django.urls import reverse

pytestmark = [pytest.mark.django_db, pytest.mark.smoke]


@pytest.mark.parametrize(
    ("route_name", "expected_section", "expected_text"),
    [
        ("main_site:main", "", "Welcome to the main site."),
        ("main_site:intro", "intro", "kept up to date"),
        ("main_site:music", "music", "Dark and Light - Artist Version"),
        ("main_site:merch", "merch", "Buddlea Unisex Sweatshirt"),
        ("main_site:art", "art", "Gig Photos"),
        ("main_site:contact", "contact", "Send Message"),
    ],
)
def test_main_site_routes_render_expected_sections(
    client, route_name: str, expected_section: str, expected_text: str
) -> None:
    """Each main-site route should render successfully with the right active section."""
    response = client.get(reverse(route_name))

    assert response.status_code == 200
    assert response.context["active_section"] == expected_section
    assert expected_text in response.content.decode()


def test_music_route_exposes_share_modal_and_player_markup(client) -> None:
    """The music page should include the reusable player/share UI."""
    response = client.get(reverse("main_site:music"))
    body = response.content.decode()

    assert "music-share-modal" in body
    assert "music-cart-modal" in body
    assert "floating-cart-button" in body
    assert "music-player-frame" in body
    assert body.count("music-share-trigger") >= 2
    assert body.count("music-buy-trigger") >= 2


def test_music_route_structured_data_points_to_track_pages(client) -> None:
    """The music-page JSON-LD should reference the dedicated public track routes."""
    response = client.get(reverse("main_site:music"))
    body = response.content.decode()

    assert response.status_code == 200
    assert "http://127.0.0.1:8000/music/dark-and-light/" in body
    assert "http://127.0.0.1:8000/music/dark-and-light-instrumental/" in body
    assert "http://127.0.0.1:8000/music/vidar/" in body
    assert "http://127.0.0.1:8000/music/#dark-and-light-artist-version" not in body


def test_music_route_renders_vidar_as_the_latest_release(client) -> None:
    """Vidar should appear first with its artwork, preview, and purchase control."""
    response = client.get(reverse("main_site:music"))
    body = response.content.decode()

    assert response.status_code == 200
    assert body.index("Vidar") < body.index("Dark and Light - Artist Version")
    assert "/static/images/album_art/vidar-cover.webp" in body
    assert "/static/audio/vidar-main-mix-ams-master-2026.mp3" in body
    assert 'href="/music/vidar/"' in body
    assert 'data-cart-item-slug="vidar"' in body


def test_music_track_route_renders_clean_service_link_page(client) -> None:
    """A track page should expose only the artwork/title and ordered service links."""
    response = client.get(reverse("main_site:music_track", args=["dark-and-light-instrumental"]))
    body = response.content.decode()

    assert response.status_code == 200
    assert response.context["active_section"] == "music"
    assert 'href="/">Josephlovesjohn.com</a>' in body
    assert "Dark and Light - Instrumental" in body
    assert "https://open.spotify.com/track/3oUvoKqq4qrlSP5VkCqhvh?si=889a04bcb1bf42b7" in body
    assert "http://itunes.apple.com/album/id1882279580?ls=1&amp;app=itunes" in body
    assert "http://itunes.apple.com/album/id/1882279580" in body
    assert "https://youtu.be/KedziCK2Ct0?si=42uMnyZpIANmINH-" in body
    assert "https://music.amazon.co.uk/albums/B0GR12KXQN?marketplaceId=A1F83G8C2ARO7P" in body
    assert "https://link.deezer.com/s/339jNY0PN3084QcnTPMfA" in body
    assert "https://tidal.com/track/503829268/u" in body
    assert "data-cart-add-url" not in body
    assert "music-player-frame" not in body
    assert "/shop/" not in body
    assert "data-cookie-banner" in body
    assert "/static/main_site/js/cookies.js" in body
    assert "/static/main_site/js/track_links.js" in body
    assert 'data-track-link-service' in body
    assert 'data-track-service="spotify"' in body
    assert 'data-track-slug="dark-and-light-instrumental"' in body
    expected_order = ["Spotify", "iTunes", "Apple Music", "Bandcamp", "YouTube", "Amazon Music", "Deezer", "TIDAL"]
    positions = [body.index(f"<span>{label}</span>") for label in expected_order]
    assert positions == sorted(positions)


def test_music_track_route_renders_plausible_pageview_script(client, settings) -> None:
    """Track pages should load Plausible so their paths appear in page reports."""
    settings.PLAUSIBLE_DOMAIN = "josephlovesjohn.com"
    settings.PLAUSIBLE_SCRIPT_SRC = "https://plausible.io/js/script.js"

    response = client.get(reverse("main_site:music_track", args=["dark-and-light-instrumental"]))
    body = response.content.decode()

    assert response.status_code == 200
    assert "window.plausible" in body
    assert '<script async src="https://plausible.io/js/script.js"></script>' in body


def test_music_track_route_omits_meta_pixel_without_configuration(client) -> None:
    """Track pages should not render Meta Pixel markup until a pixel ID is configured."""
    response = client.get(reverse("main_site:music_track", args=["dark-and-light"]))
    body = response.content.decode()

    assert response.status_code == 200
    assert "connect.facebook.net/en_US/fbevents.js" not in body
    assert "fbq(\"track\", \"PageView\")" not in body


def test_music_track_route_renders_consent_gated_meta_pixel(client, settings) -> None:
    """Configured track pages should include the Pixel script without firing it before consent."""
    settings.META_PIXEL_ID = "123456789"

    response = client.get(reverse("main_site:music_track", args=["dark-and-light"]))
    body = response.content.decode()

    assert response.status_code == 200
    assert 'var pixelId = "123456789";' in body
    assert 'getCookie("site_cookie_preference") !== "all"' in body
    assert 'document.addEventListener("site:cookie-preference-changed", loadPixel);' in body
    assert "https://connect.facebook.net/en_US/fbevents.js" in body
    assert 'fbq("init", pixelId);' in body
    assert 'fbq("track", "PageView");' in body
    assert "https://www.facebook.com/tr?id=123456789" not in body


def test_music_track_route_renders_meta_pixel_noscript_after_optional_cookie_consent(client, settings) -> None:
    """The noscript Pixel fallback should only render after optional-cookie consent."""
    settings.META_PIXEL_ID = "123456789"
    client.cookies["site_cookie_preference"] = "all"

    response = client.get(reverse("main_site:music_track", args=["dark-and-light"]))
    body = response.content.decode()

    assert response.status_code == 200
    assert "https://www.facebook.com/tr?id=123456789&amp;ev=PageView&amp;noscript=1" in body


def test_music_track_route_supports_canonical_dark_and_light_slug(client) -> None:
    """The public artist-version route should use the shorter SEO-friendly track slug."""
    response = client.get(reverse("main_site:music_track", args=["dark-and-light"]))
    body = response.content.decode()

    assert response.status_code == 200
    assert "Dark and Light - Artist Version" in body
    assert "https://open.spotify.com/track/3oUvoKqq4qrlSP5VkCqhvh?si=c0ea820a417d4845" in body
    assert "http://itunes.apple.com/album/id1870775878?ls=1&amp;app=itunes" in body
    assert "https://music.apple.com/us/song/dark-and-light/1870775884" in body
    assert "https://josephlovesjohn.bandcamp.com/track/dark-and-light" in body
    assert "https://youtu.be/FQHSHiUG_gU?si=r2wMfmQy1e7b86oh" in body
    assert "https://music.amazon.co.uk/albums/B0GHXN25VG?marketplaceId=A1F83G8C2ARO7P" in body
    assert "https://link.deezer.com/s/339jOD96TC9KXp5iQM3d1" in body
    assert response.context["seo"]["canonical_url"].endswith("/music/dark-and-light/")


def test_music_track_route_keeps_old_artist_slug_as_alias(client) -> None:
    """Existing links using the product slug should permanently redirect to the canonical page."""
    response = client.get(reverse("main_site:music_track", args=["dark-and-light-artist-version"]))

    assert response.status_code == 301
    assert response["Location"] == "/music/dark-and-light/"


def test_unknown_music_track_route_404s(client) -> None:
    """Unknown track slugs should not render a generic music page."""
    response = client.get(reverse("main_site:music_track", args=["not-a-track"]))

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("route_name", "expected_text"),
    [
        ("main_site:privacy", "Privacy Policy"),
        ("main_site:cookies", "Cookies Policy"),
        ("main_site:terms", "Terms of Sale"),
        ("main_site:refunds", "Refunds, Downloads, and Merch"),
    ],
)
def test_legal_routes_render(client, route_name: str, expected_text: str) -> None:
    """Legal-information pages should render successfully."""
    response = client.get(reverse(route_name))

    assert response.status_code == 200
    assert expected_text in response.content.decode()


def test_merch_legal_copy_describes_fourthwall_handoff(client) -> None:
    """Legal pages should identify Fourthwall as the hosted merch checkout and support route."""
    terms_body = client.get(reverse("main_site:terms")).content.decode()
    privacy_body = client.get(reverse("main_site:privacy")).content.decode()
    refunds_body = client.get(reverse("main_site:refunds")).content.decode()

    assert "Merch orders use Fourthwall-hosted checkout" in terms_body
    assert "Merch links open a Fourthwall-hosted storefront" in privacy_body
    assert "Fourthwall order-support process" in refunds_body
    assert "does not limit any consumer rights" in refunds_body


def test_legal_routes_use_empty_cart_summary_context(client) -> None:
    """Pages without cart UI should not do full cart-summary work."""
    response = client.get(reverse("main_site:privacy"))

    assert response.status_code == 200
    assert response.context["cart_summary"]["is_empty"] is True
    assert response.context["cart_summary"]["item_count"] == 0
