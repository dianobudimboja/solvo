"""Verificação de prestadores no admin: todas as vias notificam o prestador."""

from types import SimpleNamespace

import pytest
from django.contrib.admin.sites import site
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory

from apps.notifications.models import Notification
from apps.providers.models import ProviderProfile


@pytest.fixture(autouse=True)
def _static_sem_manifesto(settings):
    # Sem collectstatic nos testes o manifesto do WhiteNoise não existe.
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


pytestmark = pytest.mark.django_db


@pytest.fixture
def model_admin():
    return site._registry[ProviderProfile]


@pytest.fixture
def admin_request(make_user):
    def build(data=None):
        request = RequestFactory().post("/admin/providers/providerprofile/1/change/", data or {})
        request.user = make_user(name="Admin", is_staff=True, is_superuser=True)
        request.session = {}
        request._messages = FallbackStorage(request)
        return request

    return build


def _kinds(profile):
    return list(Notification.objects.filter(user=profile.user).values_list("kind", flat=True))


def test_botao_aprovar_verifica_e_notifica(model_admin, admin_request, make_provider):
    profile = make_provider(verified=False)
    response = model_admin.response_change(admin_request({"_approve": "1"}), profile)
    profile.refresh_from_db()
    assert response.status_code == 302
    assert profile.verification_status == "verified" and profile.verified_at
    assert _kinds(profile) == ["provider_verified"]


def test_botao_rejeitar_notifica(model_admin, admin_request, make_provider):
    profile = make_provider(verified=False)
    model_admin.response_change(admin_request({"_reject": "1"}), profile)
    profile.refresh_from_db()
    assert profile.verification_status == "rejected"
    assert _kinds(profile) == ["provider_rejected"]


def test_mudar_estado_no_formulario_tambem_notifica(model_admin, admin_request, make_provider):
    profile = make_provider(verified=False)
    profile.verification_status = "verified"  # o que o formulário faz ao guardar
    form = SimpleNamespace(
        changed_data=["verification_status"], initial={"verification_status": "pending"}
    )
    model_admin.save_model(admin_request(), profile, form, change=True)
    profile.refresh_from_db()
    assert profile.verification_status == "verified" and profile.verified_at
    assert _kinds(profile) == ["provider_verified"]


def test_guardar_sem_mudar_estado_nao_notifica(model_admin, admin_request, make_provider):
    profile = make_provider(verified=False)
    profile.bio = "Nova bio"
    form = SimpleNamespace(changed_data=["bio"], initial={"verification_status": "pending"})
    model_admin.save_model(admin_request(), profile, form, change=True)
    assert _kinds(profile) == []


def test_ficha_mostra_botoes(client, make_user, make_provider):
    admin_user = make_user(name="Admin", is_staff=True, is_superuser=True)
    client.force_login(admin_user)
    profile = make_provider(verified=False)
    html = client.get(f"/admin/providers/providerprofile/{profile.pk}/change/").content.decode()
    assert 'name="_approve"' in html and 'name="_reject"' in html
