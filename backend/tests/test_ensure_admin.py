import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError

pytestmark = pytest.mark.django_db
User = get_user_model()


def test_sem_variavel_nao_faz_nada(monkeypatch):
    monkeypatch.delenv("DJANGO_SUPERUSER_PHONE", raising=False)
    call_command("ensure_admin")
    assert not User.objects.filter(is_superuser=True).exists()


def test_cria_e_e_idempotente(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_PHONE", "923000111")
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "Solvo-Admin-2026!x")
    call_command("ensure_admin")
    admin = User.objects.get(is_superuser=True)
    assert admin.is_staff and admin.check_password("Solvo-Admin-2026!x")

    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "outra-palavra-passe-9!")
    call_command("ensure_admin")
    admin.refresh_from_db()
    assert admin.check_password("Solvo-Admin-2026!x")  # não muda a senha
    assert User.objects.filter(is_superuser=True).count() == 1


def test_promove_utilizador_existente(monkeypatch):
    user = User.objects.create_user("923000222")
    monkeypatch.setenv("DJANGO_SUPERUSER_PHONE", "923000222")
    monkeypatch.delenv("DJANGO_SUPERUSER_PASSWORD", raising=False)
    call_command("ensure_admin")
    user.refresh_from_db()
    assert user.is_superuser and user.is_staff


def test_senha_fraca_recusada(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_PHONE", "923000333")
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "123")
    with pytest.raises(CommandError):
        call_command("ensure_admin")
    assert not User.objects.filter(is_superuser=True).exists()


def test_sem_senha_para_novo(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_PHONE", "923000444")
    monkeypatch.delenv("DJANGO_SUPERUSER_PASSWORD", raising=False)
    with pytest.raises(CommandError):
        call_command("ensure_admin")
