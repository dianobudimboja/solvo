"""Login por email (OTP), em paralelo com o login por telefone."""

import json
import re
import urllib.error

import pytest

from apps.accounts import email_otp
from apps.accounts.email_otp import BrevoEmailBackend, LocMemEmailBackend
from apps.accounts.models import OTPCode, User

pytestmark = pytest.mark.django_db
REQUEST, VERIFY = "/api/v1/auth/otp/request/", "/api/v1/auth/otp/verify/"


def _code():
    return re.search(r"\b(\d{6})\b", LocMemEmailBackend.outbox[-1][2]).group(1)


def test_login_por_email_cria_conta_sem_telefone(anon):
    r = anon.post(REQUEST, {"email": "  Ana@Exemplo.AO "}, format="json")
    assert r.status_code == 202
    assert LocMemEmailBackend.outbox[-1][0] == "ana@exemplo.ao"
    assert OTPCode.objects.get().code_hash != _code()  # só o hash fica na BD

    r = anon.post(VERIFY, {"email": "ana@exemplo.ao", "code": _code()}, format="json")
    assert r.status_code == 200 and r.data["is_new"] is True and r.data["access"]
    user = User.objects.get(email="ana@exemplo.ao")
    assert user.phone is None and user.is_email_verified
    assert r.data["user"]["phone"] is None and r.data["user"]["email"] == "ana@exemplo.ao"


def test_segundo_login_por_email_nao_duplica_conta(anon):
    for _ in range(2):
        anon.post(REQUEST, {"email": "ana@exemplo.ao"}, format="json")
        r = anon.post(VERIFY, {"email": "ana@exemplo.ao", "code": _code()}, format="json")
    assert r.data["is_new"] is False and User.objects.count() == 1


def test_codigo_de_email_nao_serve_para_telefone_nem_ao_contrario(anon):
    anon.post(REQUEST, {"email": "ana@exemplo.ao"}, format="json")
    r = anon.post(VERIFY, {"phone": "923111222", "code": _code()}, format="json")
    assert r.status_code == 400


def test_exige_exactamente_um_identificador(anon):
    assert anon.post(REQUEST, {}, format="json").status_code == 400
    both = {"phone": "923111222", "email": "a@b.co"}
    assert anon.post(REQUEST, both, format="json").status_code == 400
    assert anon.post(REQUEST, {"email": "isto-nao-e-email"}, format="json").status_code == 400


def test_limites_de_tentativas_e_de_pedidos(anon, settings):
    anon.post(REQUEST, {"email": "ana@exemplo.ao"}, format="json")
    good = _code()
    wrong = "000000" if good != "000000" else "111111"
    for _ in range(settings.OTP_MAX_ATTEMPTS):
        anon.post(VERIFY, {"email": "ana@exemplo.ao", "code": wrong}, format="json")
    assert (
        anon.post(VERIFY, {"email": "ana@exemplo.ao", "code": good}, format="json").status_code
        == 400
    )

    for _ in range(settings.OTP_MAX_PER_WINDOW):
        anon.post(REQUEST, {"email": "outra@exemplo.ao"}, format="json")
    assert anon.post(REQUEST, {"email": "outra@exemplo.ao"}, format="json").status_code == 429


def test_falha_do_fornecedor_da_503_e_nao_gasta_pedido(anon, monkeypatch):
    def boom(*a, **k):
        raise email_otp.EmailError("Não conseguimos enviar o email agora.")

    monkeypatch.setattr("apps.accounts.views.send_email_code", boom)
    r = anon.post(REQUEST, {"email": "ana@exemplo.ao"}, format="json")
    assert r.status_code == 503 and OTPCode.objects.count() == 0


def test_telefone_de_contacto_validado_e_login_inalterado(api, client_user):
    r = api.patch("/api/v1/me/", {"contact_phone": "923 456 789"}, format="json")
    assert r.status_code == 200 and r.data["contact_phone"] == "+244923456789"
    assert api.patch("/api/v1/me/", {"contact_phone": "123"}, format="json").status_code == 400
    # email e telefone de login não se mudam por PATCH (são identidade)
    phone = client_user.phone
    api.patch("/api/v1/me/", {"phone": "+244999999999", "email": "x@y.co"}, format="json")
    client_user.refresh_from_db()
    assert client_user.phone == phone and client_user.email is None


def test_contacto_de_conta_so_com_email_usa_o_numero_indicado(make_user):
    user = User.objects.create_user(email="ana@exemplo.ao", name="Ana")
    assert user.contact_number == ""
    user.contact_phone = "+244923456789"
    assert user.contact_number == "+244923456789"
    assert make_user().contact_number.startswith("+244")  # conta por telefone


def test_brevo_envia_pedido_certo(monkeypatch, settings):
    settings.BREVO_API_KEY, settings.BREVO_SENDER_EMAIL = "k-123", "solvo@exemplo.ao"
    seen = {}

    class Resp:
        status = 201

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(request, timeout):
        seen["req"], seen["timeout"] = request, timeout
        return Resp()

    monkeypatch.setattr(email_otp.urllib.request, "urlopen", fake_urlopen)
    BrevoEmailBackend().send("ana@exemplo.ao", "assunto", "texto 123456")
    req = seen["req"]
    body = json.loads(req.data)
    assert req.full_url == "https://api.brevo.com/v3/smtp/email"
    assert req.get_header("Api-key") == "k-123"
    assert (
        body["to"] == [{"email": "ana@exemplo.ao"}]
        and body["sender"]["email"] == "solvo@exemplo.ao"
    )
    assert seen["timeout"] == 10


def test_brevo_sem_configuracao_ou_recusado_da_erro_seguro(monkeypatch, settings):
    settings.BREVO_API_KEY = settings.BREVO_SENDER_EMAIL = ""
    with pytest.raises(email_otp.EmailError):
        BrevoEmailBackend().send("a@b.co", "s", "t")

    settings.BREVO_API_KEY, settings.BREVO_SENDER_EMAIL = "k", "s@e.ao"

    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 401, "no", {}, None)

    monkeypatch.setattr(email_otp.urllib.request, "urlopen", refuse)
    with pytest.raises(email_otp.EmailError) as exc:
        BrevoEmailBackend().send("a@b.co", "s", "t")
    assert "401" not in str(exc.value) and "k" != str(exc.value)  # nada interno ao cliente
