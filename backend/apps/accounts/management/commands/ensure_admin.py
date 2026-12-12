"""Cria o primeiro administrador a partir de variáveis de ambiente.

Pensado para o arranque em produção (start.sh), onde não há consola:

    DJANGO_SUPERUSER_PHONE=+2449XXXXXXXX
    DJANGO_SUPERUSER_PASSWORD=<palavra-passe forte>

Idempotente: se o utilizador já existir, garante que é administrador mas
nunca altera a palavra-passe (mudá-la faz-se no próprio admin).
"""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.core.phone import normalize_phone

MIN_LENGTH = 12


class Command(BaseCommand):
    help = "Cria/promove o administrador definido em DJANGO_SUPERUSER_PHONE."

    def handle(self, *args, **options):
        phone = os.environ.get("DJANGO_SUPERUSER_PHONE", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not phone:
            self.stdout.write("ensure_admin: DJANGO_SUPERUSER_PHONE não definido; nada a fazer.")
            return
        try:
            phone = normalize_phone(phone)
        except Exception as exc:  # noqa: BLE001 - mensagem legível no log
            raise CommandError(f"DJANGO_SUPERUSER_PHONE inválido: {exc}") from exc

        User = get_user_model()
        user = User.objects.filter(phone=phone).first()
        if user:
            changed = not (user.is_staff and user.is_superuser)
            user.is_staff = user.is_superuser = True
            if changed:
                user.save(update_fields=["is_staff", "is_superuser"])
            state = "promovido" if changed else "sem alterações"
            self.stdout.write(f"ensure_admin: {phone} já existe ({state}).")
            return

        if not password:
            raise CommandError("DJANGO_SUPERUSER_PASSWORD é obrigatório para criar o admin.")
        # O login normal é por OTP, por isso o projecto não define validadores
        # de senha; para o admin exigimos pelo menos 12 caracteres.
        if len(password) < MIN_LENGTH:
            raise CommandError(f"DJANGO_SUPERUSER_PASSWORD precisa de {MIN_LENGTH}+ caracteres.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        User.objects.create_superuser(phone, password)
        self.stdout.write(f"ensure_admin: administrador {phone} criado.")
