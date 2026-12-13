import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.email_otp import LocMemEmailBackend
from apps.accounts.models import User
from apps.accounts.sms import LocMemSMSBackend
from apps.catalog.models import Category
from apps.catalog.seed import seed_categories
from apps.core.geo import make_point
from apps.providers.models import Offer, ProviderProfile

# Pontos reais de Luanda.
TALATONA = (-8.9167, 13.1833)
MORRO_BENTO = (-8.8916, 13.2083)  # ~4 km de Talatona
VIANA = (-8.9036, 13.3745)  # ~21 km de Talatona
CACUACO = (-8.7769, 13.3700)  # ~26 km de Talatona


@pytest.fixture(autouse=True)
def _settings(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.SMS_BACKEND = "apps.accounts.sms.LocMemSMSBackend"
    settings.OTP_EMAIL_BACKEND = "apps.accounts.email_otp.LocMemEmailBackend"
    settings.PROVIDER_REQUIRE_VERIFICATION = True
    no_throttle = {"otp_request": None, "otp_verify": None, "image_upload": None}
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": no_throttle}
    settings.CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
    LocMemSMSBackend.outbox.clear()
    LocMemEmailBackend.outbox.clear()


@pytest.fixture
def categories(db):
    seed_categories()
    return {c.slug: c for c in Category.objects.all()}


def _client_for(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def make_user(db):
    counter = iter(range(100, 999))

    def factory(name="Cliente", **extra):
        return User.objects.create_user(phone=f"923000{next(counter)}", name=name, **extra)

    return factory


@pytest.fixture
def make_provider(make_user, categories):
    def factory(
        name="Joana Unhas",
        where=TALATONA,
        slugs=("manicure-pedicure",),
        verified=True,
        radius_km=10,
        price=None,
        kind="individual",
    ):
        user = make_user(name=name)
        profile = ProviderProfile.objects.create(
            user=user,
            display_name=name,
            kind=kind,
            location=make_point(*where),
            radius_km=radius_km,
            verification_status="verified" if verified else "pending",
            verified_at=timezone.now() if verified else None,
        )
        profile.categories.set([categories[s] for s in slugs])
        if price is not None:
            Offer.objects.create(
                provider=profile,
                category=categories[slugs[0]],
                title=f"{name} — serviço",
                price_from=price,
            )
        return profile

    return factory


@pytest.fixture
def client_user(make_user):
    return make_user(name="Diano")


@pytest.fixture
def api(client_user):
    return _client_for(client_user)


@pytest.fixture
def as_user():
    return _client_for


@pytest.fixture
def anon():
    return APIClient()
