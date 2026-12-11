import re

import pytest

from apps.accounts.models import OTPCode, User
from apps.accounts.sms import LocMemSMSBackend
from apps.core.phone import InvalidPhone, mask_phones, normalize_phone


@pytest.mark.parametrize(
    "raw", ["923456789", "923 456 789", "+244 923 456 789", "00244923456789", "244923456789"]
)
def test_normalize_phone_accepts_angolan_formats(raw):
    assert normalize_phone(raw) == "+244923456789"


@pytest.mark.parametrize("raw", ["12345", "823456789", "+351912345678", ""])
def test_normalize_phone_rejects_invalid(raw):
    with pytest.raises(InvalidPhone):
        normalize_phone(raw)


def test_mask_phones_hides_numbers_in_text():
    text = "liga-me para 923 456 789 ou +244-912-345-678, custa 15000 Kz"
    masked = mask_phones(text)
    assert "923" not in masked and "912" not in masked
    assert "15000 Kz" in masked  # preços (menos de 9 dígitos) ficam


def _last_code():
    phone, message = LocMemSMSBackend.outbox[-1]
    return phone, re.search(r"\d{6}", message).group()


def test_otp_login_creates_account_and_returns_tokens(anon, db):
    r = anon.post("/api/v1/auth/otp/request/", {"phone": "923 111 222"}, format="json")
    assert r.status_code == 202
    phone, code = _last_code()
    assert phone == "+244923111222"
    assert OTPCode.objects.get().code_hash != code  # só o hash fica na BD

    r = anon.post("/api/v1/auth/otp/verify/", {"phone": "923111222", "code": code}, format="json")
    assert r.status_code == 200, r.data
    assert r.data["is_new"] is True and r.data["access"] and r.data["refresh"]
    assert User.objects.get(phone="+244923111222").is_phone_verified

    # O código não pode ser reutilizado; o segundo login já não é conta nova.
    r = anon.post("/api/v1/auth/otp/verify/", {"phone": "923111222", "code": code}, format="json")
    assert r.status_code == 400
    anon.post("/api/v1/auth/otp/request/", {"phone": "923111222"}, format="json")
    _, code2 = _last_code()
    r = anon.post("/api/v1/auth/otp/verify/", {"phone": "923111222", "code": code2}, format="json")
    assert r.data["is_new"] is False


def test_otp_wrong_code_and_attempt_limit(anon, db, settings):
    anon.post("/api/v1/auth/otp/request/", {"phone": "923111333"}, format="json")
    _, code = _last_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(settings.OTP_MAX_ATTEMPTS):
        r = anon.post(
            "/api/v1/auth/otp/verify/", {"phone": "923111333", "code": wrong}, format="json"
        )
        assert r.status_code == 400
    # Esgotadas as tentativas, nem o código certo serve.
    r = anon.post("/api/v1/auth/otp/verify/", {"phone": "923111333", "code": code}, format="json")
    assert r.status_code == 400


def test_otp_request_rate_limited_per_phone(anon, db, settings):
    for _ in range(settings.OTP_MAX_PER_WINDOW):
        assert (
            anon.post(
                "/api/v1/auth/otp/request/", {"phone": "923111444"}, format="json"
            ).status_code
            == 202
        )
    r = anon.post("/api/v1/auth/otp/request/", {"phone": "923111444"}, format="json")
    assert r.status_code == 429


def test_suspended_user_cannot_log_in(anon, make_user):
    user = make_user()
    user.is_active = False
    user.save()
    anon.post("/api/v1/auth/otp/request/", {"phone": user.phone}, format="json")
    _, code = _last_code()
    r = anon.post("/api/v1/auth/otp/verify/", {"phone": user.phone, "code": code}, format="json")
    assert r.status_code == 403


def test_me_get_and_update(api, client_user):
    r = api.get("/api/v1/me/")
    assert r.data["phone"] == client_user.phone and r.data["is_provider"] is False
    r = api.patch(
        "/api/v1/me/", {"name": "Diano C. Budimbo Já", "phone": "+244911111111"}, format="json"
    )
    client_user.refresh_from_db()
    assert client_user.name == "Diano C. Budimbo Já"
    assert client_user.phone != "+244911111111"  # o telefone não muda por aqui
