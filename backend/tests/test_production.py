"""Coisas que só importam em produção: SMS real, contas de revisão, ficheiros."""

import io
import json
import os
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest
from django.core.files.storage import storages

from apps.accounts import sms
from apps.accounts.models import OTPCode
from apps.providers.models import ProviderProfile

PHONE = "+244923456789"

pytestmark = pytest.mark.django_db


class FakeResponse:
    status = 202

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def kamba(settings, monkeypatch):
    settings.SMS_BACKEND = "apps.accounts.sms.KambaSMSBackend"
    settings.KAMBASMS_API_KEY = "kamba_test_123"
    settings.KAMBASMS_SENDER_ID = "SOLVO"
    sent = []

    def fake_urlopen(request, timeout):
        sent.append((request, timeout))
        return FakeResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    return sent


def test_kambasms_envia_pela_api(anon, kamba):
    r = anon.post("/api/v1/auth/otp/request/", {"phone": "923456789"}, format="json")

    assert r.status_code == 202
    ((request, timeout),) = kamba
    assert request.full_url == "https://api.kambasms.ao/messages/send"
    assert request.get_method() == "POST"
    assert request.headers["X-api-key"] == "kamba_test_123"
    assert request.headers["Idempotency-key"]  # evita envios duplicados em retries
    body = json.loads(request.data)
    assert body["to"] == PHONE and body["sender_id"] == "SOLVO"
    assert "Solvo: o teu código é" in body["text"]
    assert timeout == 10


def test_kambasms_falha_devolve_503_e_nao_gasta_tentativa(anon, kamba, monkeypatch):
    def boom(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, 402, "Payment Required", {}, io.BytesIO(b"sem saldo")
        )

    monkeypatch.setattr("urllib.request.urlopen", boom)
    r = anon.post("/api/v1/auth/otp/request/", {"phone": "923456789"}, format="json")

    assert r.status_code == 503
    assert "Não conseguimos enviar" in r.data["detail"]
    assert OTPCode.objects.count() == 0  # não conta para o limite de pedidos


def test_kambasms_sem_rede(anon, kamba, monkeypatch):
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda request, timeout: (_ for _ in ()).throw(urllib.error.URLError("timeout")),
    )
    assert (
        anon.post("/api/v1/auth/otp/request/", {"phone": "923456789"}, format="json").status_code
        == 503
    )


def test_kambasms_sem_chave_nao_tenta(settings):
    settings.KAMBASMS_API_KEY = ""
    with pytest.raises(sms.SMSError):
        sms.KambaSMSBackend().send(PHONE, "x")


def test_numero_de_revisao_usa_codigo_fixo_sem_sms(anon, settings, kamba):
    settings.OTP_FIXED_CODES = {"+244900000001": "246810"}

    assert (
        anon.post("/api/v1/auth/otp/request/", {"phone": "900000001"}, format="json").status_code
        == 202
    )
    assert kamba == []  # nenhum SMS
    r = anon.post(
        "/api/v1/auth/otp/verify/", {"phone": "900000001", "code": "246810"}, format="json"
    )
    assert r.status_code == 200 and r.data["access"]

    # Outros números continuam a receber códigos aleatórios por SMS.
    anon.post("/api/v1/auth/otp/request/", {"phone": "923456789"}, format="json")
    assert len(kamba) == 1


def test_parse_dos_codigos_fixos():
    from config.settings import _fixed_codes

    assert _fixed_codes(["+244900000001:246810", "900:12", "+244900000002:abc123", ""]) == {
        "+244900000001": "246810"
    }


def test_bi_e_selfie_usam_armazenamento_privado():
    for name in ("id_document", "selfie"):
        assert ProviderProfile._meta.get_field(name).storage is storages["private"]
    # Fotos de perfil e logótipos: armazenamento público por omissão.
    assert ProviderProfile._meta.get_field("logo").storage is not storages["private"]


def test_configuracao_de_producao_passa_check_deploy():
    """Arranca o Django como no Render (DEBUG=False, S3) e corre check --deploy."""
    env = {
        **os.environ,
        "DEBUG": "False",
        "SECRET_KEY": "x" * 60 + "aB3$",
        "ALLOWED_HOSTS": "solvo-api-ecpj.onrender.com",
        "CSRF_TRUSTED_ORIGINS": "https://solvo-api-ecpj.onrender.com",
        "AWS_STORAGE_BUCKET_NAME": "solvo-public",
        "AWS_PRIVATE_BUCKET_NAME": "solvo-private",
        "AWS_ACCESS_KEY_ID": "id",
        "AWS_SECRET_ACCESS_KEY": "secret",
        "AWS_S3_ENDPOINT_URL": "https://abc.supabase.co/storage/v1/s3",
        "AWS_S3_PUBLIC_DOMAIN": "abc.supabase.co/storage/v1/object/public/solvo-public",
        "SMS_BACKEND": "apps.accounts.sms.KambaSMSBackend",
    }
    code = (
        "import django; django.setup()\n"
        "from django.conf import settings as s\n"
        "from django.core.files.storage import storages as st\n"
        "d, p = st['default'], st['private']\n"
        "print(type(d).__name__, type(p).__name__, p.querystring_auth, d.querystring_auth,"
        " s.SECURE_PROXY_SSL_HEADER[1])"
    )
    backend = Path(__file__).resolve().parent.parent
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=backend,
        env={**env, "DJANGO_SETTINGS_MODULE": "config.settings"},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert out == ["S3Storage", "S3Storage", "True", "False", "https"]

    check = subprocess.run(
        [sys.executable, "manage.py", "check", "--deploy", "--fail-level", "ERROR"],
        cwd=backend,
        env=env,
        capture_output=True,
        text=True,
    )
    assert check.returncode == 0, check.stdout + check.stderr
