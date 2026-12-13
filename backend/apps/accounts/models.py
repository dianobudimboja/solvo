import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.core.phone import normalize_phone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, phone=None, password=None, **extra):
        # Conta por telefone (SMS) ou só por email (OTP por email).
        phone = normalize_phone(phone) if phone else None
        if extra.get("email"):
            extra["email"] = extra["email"].strip().lower()
        user = self.model(phone=phone, **extra)
        if password:
            user.set_password(password)
        else:
            # Utilizadores da app entram só por OTP: não há palavra-passe.
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_phone_verified", True)
        return self.create_user(phone, password, **extra)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    """Uma conta Solvo. A mesma conta pode ser cliente e prestador."""

    # Identidade de login: telefone (SMS) e/ou email (OTP por email). Pelo menos
    # um. Só contam como identidade depois de verificados pelo código.
    phone = models.CharField("telefone", max_length=16, unique=True, null=True, blank=True)
    email = models.EmailField("email", unique=True, null=True, blank=True)
    # Número que o utilizador indica para ser contactado (botão "Ligar" depois
    # do aceite). NÃO é identidade de login: nunca foi verificado por SMS.
    contact_phone = models.CharField("telefone de contacto", max_length=16, blank=True)
    name = models.CharField("nome", max_length=120, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    is_phone_verified = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "utilizador"
        verbose_name_plural = "utilizadores"

    def __str__(self) -> str:
        return self.name or self.phone or self.email or f"#{self.pk}"

    @property
    def contact_number(self) -> str:
        """O número a mostrar ao outro lado: o verificado, senão o indicado."""
        return self.phone or self.contact_phone

    @property
    def is_provider(self) -> bool:
        return hasattr(self, "provider_profile")


def _hash_code(identifier: str, code: str) -> str:
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"{identifier}:{code}".encode(), hashlib.sha256).hexdigest()


class OTPCode(models.Model):
    """Código de uso único enviado por SMS ou email. Guardamos só o hash."""

    phone = models.CharField(max_length=16, db_index=True, blank=True, default="")
    email = models.EmailField(db_index=True, blank=True, default="")
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"OTP {self.identifier}"

    @property
    def identifier(self) -> str:
        return self.phone or self.email

    @staticmethod
    def _key(phone: str = "", email: str = "") -> dict[str, str]:
        return {"phone": phone} if phone else {"email": email}

    @classmethod
    def issue(
        cls, phone: str = "", code: str | None = None, *, email: str = ""
    ) -> tuple["OTPCode", str]:
        code = code or "".join(secrets.choice("0123456789") for _ in range(settings.OTP_LENGTH))
        otp = cls.objects.create(
            **cls._key(phone, email),
            code_hash=_hash_code(phone or email, code),
            expires_at=timezone.now() + timedelta(seconds=settings.OTP_TTL_SECONDS),
        )
        return otp, code

    @classmethod
    def latest_open(cls, phone: str = "", email: str = ""):
        return cls.objects.filter(**cls._key(phone, email), used_at__isnull=True).first()

    @classmethod
    def recent_count(cls, phone: str = "", email: str = "") -> int:
        since = timezone.now() - timedelta(seconds=settings.OTP_WINDOW_SECONDS)
        return cls.objects.filter(**cls._key(phone, email), created_at__gte=since).count()

    @property
    def is_usable(self) -> bool:
        return (
            self.used_at is None
            and self.expires_at > timezone.now()
            and self.attempts < settings.OTP_MAX_ATTEMPTS
        )

    def verify(self, code: str) -> bool:
        """Conta a tentativa e devolve True se o código bater certo."""
        self.attempts += 1
        ok = self.is_usable and hmac.compare_digest(
            self.code_hash, _hash_code(self.identifier, code)
        )
        if ok:
            self.used_at = timezone.now()
        self.save(update_fields=["attempts", "used_at"])
        return ok
