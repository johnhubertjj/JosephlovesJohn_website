"""Tests for environment-driven Django settings helpers."""

import importlib
import os
import subprocess
import sys
from pathlib import Path

import pytest
from josephlovesjohn_site import settings
from josephlovesjohn_site.storage import S3CompatibleMediaStorage

pytestmark = pytest.mark.smoke


@pytest.mark.parametrize(
    ("environment", "expected_error"),
    [
        ({"DEBUG": "false"}, "Production requires a strong SECRET_KEY"),
        ({"DEBUG": "false", "SECRET_KEY": "short"}, "Production requires a strong SECRET_KEY"),
        ({"DEBUG": "false", "SECRET_KEY": "a" * 60}, "Production requires a strong SECRET_KEY"),
        (
            {"DEBUG": "false", "SECRET_KEY": "django-insecure-" + "abcdef0123456789" * 4},
            "Production requires a strong SECRET_KEY",
        ),
        ({"RENDER": "true", "DEBUG": "true"}, "DEBUG must be false on Render"),
        ({"RENDER": "true"}, "Production requires a strong SECRET_KEY"),
        ({}, ""),
        (
            {"RENDER": "true", "SECRET_KEY": "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"},
            "",
        ),
    ],
)
def test_startup_security_guards(environment: dict[str, str], expected_error: str, tmp_path: Path) -> None:
    """Validate production startup in isolation from local dotenv and Django state."""
    env = {key: value for key, value in os.environ.items() if key not in {
        "DEBUG", "SECRET_KEY", "RENDER", "RENDER_EXTERNAL_HOSTNAME", "RENDER_EXTERNAL_URL",
    }}
    env.update(environment)
    env["DOTENV_PATH"] = str(tmp_path / "missing.env")
    result = subprocess.run(
        [sys.executable, "-c", "import josephlovesjohn_site.settings"],
        env=env, capture_output=True, text=True, check=False,
    )
    if expected_error:
        assert result.returncode != 0
        assert expected_error in result.stderr
    else:
        assert result.returncode == 0, result.stderr


def test_env_bool_parses_truthy_and_falsy_values(monkeypatch: pytest.MonkeyPatch) -> None:
    """Boolean helper should understand common truthy and falsy env values."""
    monkeypatch.setenv("TEST_BOOL", "yes")
    assert settings._env_bool("TEST_BOOL") is True

    monkeypatch.setenv("TEST_BOOL", "0")
    assert settings._env_bool("TEST_BOOL", default=True) is False


def test_env_int_falls_back_for_invalid_values(monkeypatch: pytest.MonkeyPatch) -> None:
    """Integer helper should fall back safely for invalid env values."""
    monkeypatch.setenv("TEST_INT", "42")
    assert settings._env_int("TEST_INT", default=1) == 42

    monkeypatch.setenv("TEST_INT", "invalid")
    assert settings._env_int("TEST_INT", default=7) == 7


def test_env_list_strips_blank_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    """List helper should return normalized comma-separated values."""
    monkeypatch.setenv("TEST_LIST", "example.com, www.example.com, ,api.example.com")

    assert settings._env_list("TEST_LIST") == [
        "example.com",
        "www.example.com",
        "api.example.com",
    ]


def test_settings_use_sqlite_when_database_url_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """The project should keep SQLite as the local-development fallback."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3"
        assert str(reloaded.DATABASES["default"]["NAME"]).endswith("db.sqlite3")
    finally:
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_settings_use_database_url_when_present(monkeypatch: pytest.MonkeyPatch) -> None:
    """Production-style DATABASE_URL values should configure Postgres."""
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://render_user:secret@render-postgres:5432/jlj_prod",
    )
    monkeypatch.setenv("DATABASE_CONN_MAX_AGE", "900")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"
        assert reloaded.DATABASES["default"]["NAME"] == "jlj_prod"
        assert reloaded.DATABASES["default"]["USER"] == "render_user"
        assert reloaded.DATABASES["default"]["HOST"] == "render-postgres"
        assert reloaded.DATABASES["default"]["PORT"] == 5432
        assert reloaded.DATABASES["default"]["CONN_MAX_AGE"] == 900
    finally:
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.delenv("DATABASE_CONN_MAX_AGE", raising=False)
        importlib.reload(settings)


def test_blank_private_downloads_root_falls_back_to_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Blank private download roots should not collapse to the repo root."""
    monkeypatch.setenv("PRIVATE_DOWNLOADS_ROOT", "")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.PRIVATE_DOWNLOADS_ROOT == reloaded.MEDIA_ROOT / "private_downloads"
    finally:
        monkeypatch.delenv("PRIVATE_DOWNLOADS_ROOT", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_settings_enable_redis_cache_and_cached_sessions_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    """A REDIS_URL should switch cache/session settings to shared backends."""
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:6379/1")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.CACHES["default"]["BACKEND"] == "django.core.cache.backends.redis.RedisCache"
        assert reloaded.CACHES["default"]["LOCATION"] == "redis://127.0.0.1:6379/1"
        assert reloaded.SESSION_ENGINE == "django.contrib.sessions.backends.cached_db"
        assert reloaded.SESSION_CACHE_ALIAS == "default"
    finally:
        monkeypatch.delenv("REDIS_URL", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_settings_enable_object_storage_media_backend_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    """Public uploaded media should switch to object storage when configured."""
    monkeypatch.setenv("MEDIA_FILES_BUCKET_NAME", "jlj-media")
    monkeypatch.setenv("MEDIA_FILES_BASE_URL", "https://pub.example.com")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.MEDIA_STORAGE_BACKEND == "josephlovesjohn_site.storage.S3CompatibleMediaStorage"
        assert reloaded.STORAGES["default"]["BACKEND"] == "josephlovesjohn_site.storage.S3CompatibleMediaStorage"
        assert reloaded.MEDIA_URL == "https://pub.example.com/"
    finally:
        monkeypatch.delenv("MEDIA_FILES_BUCKET_NAME", raising=False)
        monkeypatch.delenv("MEDIA_FILES_BASE_URL", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_s3_compatible_media_storage_url_requires_a_name(monkeypatch: pytest.MonkeyPatch) -> None:
    """Storage URLs should fail clearly when Django asks for a blank name."""
    monkeypatch.setattr(settings, "MEDIA_FILES_BASE_URL", "https://pub.example.com")
    storage = S3CompatibleMediaStorage()

    with pytest.raises(ValueError, match="file name"):
        storage.url(None)


def test_settings_load_dotenv_values_when_present(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Local .env values should be loaded when the shell does not provide them."""
    dotenv_path = tmp_path / ".env"
    dotenv_path.write_text(
        "DEBUG=false\nSECRET_KEY=0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ\n"
        "ALLOWED_HOSTS=example.com,www.example.com\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("DOTENV_PATH", str(dotenv_path))
    monkeypatch.delenv("DEBUG", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("ALLOWED_HOSTS", raising=False)

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.DEBUG is False
        assert reloaded.SECRET_KEY == "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        assert reloaded.ALLOWED_HOSTS == ["example.com", "www.example.com"]
    finally:
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        monkeypatch.delenv("DEBUG", raising=False)
        monkeypatch.delenv("SECRET_KEY", raising=False)
        monkeypatch.delenv("ALLOWED_HOSTS", raising=False)
        importlib.reload(settings)


def test_dotenv_does_not_override_real_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Actual environment variables should take precedence over .env values."""
    dotenv_path = tmp_path / ".env"
    dotenv_path.write_text("SECRET_KEY=from-dotenv\n", encoding="utf-8")

    monkeypatch.setenv("DOTENV_PATH", str(dotenv_path))
    monkeypatch.setenv("SECRET_KEY", "from-shell")

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.SECRET_KEY == "from-shell"
    finally:
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        monkeypatch.delenv("SECRET_KEY", raising=False)
        importlib.reload(settings)


def test_settings_expose_plausible_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Analytics settings should read Plausible values from the environment."""
    monkeypatch.setenv("PLAUSIBLE_DOMAIN", "josephlovesjohn.com")
    monkeypatch.setenv("PLAUSIBLE_SCRIPT_SRC", "https://plausible.example/js/pa-example.js")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.PLAUSIBLE_DOMAIN == "josephlovesjohn.com"
        assert reloaded.PLAUSIBLE_SCRIPT_SRC == "https://plausible.example/js/pa-example.js"
    finally:
        monkeypatch.delenv("PLAUSIBLE_DOMAIN", raising=False)
        monkeypatch.delenv("PLAUSIBLE_SCRIPT_SRC", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_settings_expose_meta_pixel_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Meta Pixel should be configurable without hard-coding the account ID."""
    monkeypatch.setenv("META_PIXEL_ID", "123456789")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.META_PIXEL_ID == "123456789"
    finally:
        monkeypatch.delenv("META_PIXEL_ID", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_resend_api_key_configures_default_smtp_email_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    """A Resend API key should opt email delivery into Resend SMTP defaults."""
    for name in (
        "EMAIL_BACKEND",
        "EMAIL_HOST",
        "EMAIL_HOST_USER",
        "EMAIL_HOST_PASSWORD",
        "DEFAULT_FROM_EMAIL",
        "RESEND_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"
        assert reloaded.EMAIL_HOST == "smtp.resend.com"
        assert reloaded.EMAIL_PORT == 587
        assert reloaded.EMAIL_HOST_USER == "resend"
        assert reloaded.EMAIL_HOST_PASSWORD == "re_test_key"
        assert reloaded.EMAIL_USE_TLS is True
        assert reloaded.DEFAULT_FROM_EMAIL == "josephlovesjohn@gmail.com"
    finally:
        monkeypatch.delenv("RESEND_API_KEY", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_settings_expose_site_url_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Canonical site URLs should be configurable from the environment."""
    monkeypatch.setenv("SITE_URL", "https://josephlovesjohn.com/")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.SITE_URL == "https://josephlovesjohn.com"
    finally:
        monkeypatch.delenv("SITE_URL", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_render_preview_defaults_site_url_hosts_and_csrf(monkeypatch: pytest.MonkeyPatch) -> None:
    """Render preview metadata should automatically trust the preview hostname."""
    monkeypatch.delenv("SITE_URL", raising=False)
    monkeypatch.delenv("ALLOWED_HOSTS", raising=False)
    monkeypatch.delenv("CSRF_TRUSTED_ORIGINS", raising=False)
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("SECRET_KEY", "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "josephlovesjohn-website-pr-16.onrender.com")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://josephlovesjohn-website-pr-16.onrender.com/")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.SITE_URL == "https://josephlovesjohn-website-pr-16.onrender.com"
        assert reloaded.ALLOWED_HOSTS == ["josephlovesjohn-website-pr-16.onrender.com"]
        assert reloaded.CSRF_TRUSTED_ORIGINS == ["https://josephlovesjohn-website-pr-16.onrender.com"]
    finally:
        monkeypatch.delenv("DEBUG", raising=False)
        monkeypatch.delenv("RENDER_EXTERNAL_HOSTNAME", raising=False)
        monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)


def test_explicit_site_url_wins_over_render_external_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """An explicit canonical domain should override Render's ephemeral preview URL."""
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("SECRET_KEY", "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    monkeypatch.setenv("SITE_URL", "https://josephlovesjohn.com/")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "josephlovesjohn-website-pr-16.onrender.com")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://josephlovesjohn-website-pr-16.onrender.com/")
    monkeypatch.setenv("DOTENV_PATH", str(Path(__file__).parent / "missing.env"))

    reloaded = importlib.reload(settings)
    try:
        assert reloaded.SITE_URL == "https://josephlovesjohn.com"
        assert "josephlovesjohn-website-pr-16.onrender.com" in reloaded.ALLOWED_HOSTS
        assert "https://josephlovesjohn-website-pr-16.onrender.com" in reloaded.CSRF_TRUSTED_ORIGINS
    finally:
        monkeypatch.delenv("SITE_URL", raising=False)
        monkeypatch.delenv("DEBUG", raising=False)
        monkeypatch.delenv("RENDER_EXTERNAL_HOSTNAME", raising=False)
        monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
        monkeypatch.delenv("DOTENV_PATH", raising=False)
        importlib.reload(settings)
