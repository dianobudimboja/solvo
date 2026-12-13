import secrets

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


def _generate_reference_code() -> str:
    return f"DEL-{secrets.token_hex(4).upper()}"


class AccountDeletionRequest(TimeStampedModel):
    """Pedido público de eliminação de conta.

    Regista apenas a intenção de eliminação; nunca elimina ou altera contas
    automaticamente e exige validação prévia da identidade do titular.
    """

    class IdentifierType(models.TextChoices):
        EMAIL = "email", "Email"
        PHONE = "phone", "Telefone"

    class Status(models.TextChoices):
        PENDING_VERIFICATION = "pending_verification", "Aguarda validação de identidade"
        IDENTITY_VERIFIED = "identity_verified", "Identidade validada"
        COMPLETED = "completed", "Eliminação concluída"
        REJECTED = "rejected", "Rejeitado / não confirmado"

    reference_code = models.CharField(
        "código de referência", max_length=16, unique=True, editable=False
    )
    identifier_type = models.CharField(
        "tipo de identificador", max_length=10, choices=IdentifierType.choices
    )
    identifier = models.CharField("identificador", max_length=254, db_index=True)
    reason = models.TextField("motivo", max_length=500, blank=True)
    status = models.CharField(
        "estado",
        max_length=24,
        choices=Status.choices,
        default=Status.PENDING_VERIFICATION,
    )
    verification_method = models.CharField("método de validação", max_length=120, blank=True)
    verified_at = models.DateTimeField("identidade validada em", null=True, blank=True)
    processed_at = models.DateTimeField("concluído em", null=True, blank=True)
    admin_notes = models.TextField("notas internas", blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "pedido de eliminação de conta"
        verbose_name_plural = "pedidos de eliminação de conta"

    def __str__(self) -> str:
        return f"{self.reference_code} ({self.get_status_display()})"

    def save(self, *args, **kwargs) -> None:
        if not self.reference_code:
            code = _generate_reference_code()
            while AccountDeletionRequest.objects.filter(reference_code=code).exists():
                code = _generate_reference_code()
            self.reference_code = code
        super().save(*args, **kwargs)

    def clean(self) -> None:
        super().clean()
        if self.status == self.Status.COMPLETED and self.verified_at is None:
            raise ValidationError(
                {
                    "status": (
                        "A identidade do titular deve ser validada antes de concluir a eliminação."
                    )
                }
            )

    def mark_identity_verified(self, method: str = "") -> None:
        self.status = self.Status.IDENTITY_VERIFIED
        self.verified_at = timezone.now()
        if method:
            self.verification_method = method
        self.save(update_fields=["status", "verified_at", "verification_method", "updated_at"])

    def mark_completed(self) -> None:
        if self.status != self.Status.IDENTITY_VERIFIED or self.verified_at is None:
            raise ValidationError(
                "A identidade do titular deve ser validada antes de concluir a eliminação."
            )
        self.status = self.Status.COMPLETED
        self.processed_at = timezone.now()
        self.save(update_fields=["status", "processed_at", "updated_at"])

    def mark_rejected(self) -> None:
        self.status = self.Status.REJECTED
        self.processed_at = timezone.now()
        self.save(update_fields=["status", "processed_at", "updated_at"])
