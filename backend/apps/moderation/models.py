from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Report(TimeStampedModel):
    """Denúncia de um utilizador. A equipa revê e pode suspender a conta."""

    class Reason(models.TextChoices):
        FRAUD = "fraud", "Fraude ou burla"
        SAFETY = "safety", "Segurança"
        HARASSMENT = "harassment", "Assédio ou linguagem ofensiva"
        NO_SHOW = "no_show", "Não apareceu"
        FAKE_PROFILE = "fake_profile", "Perfil falso"
        OTHER = "other", "Outro"

    class Status(models.TextChoices):
        OPEN = "open", "Aberta"
        REVIEWED = "reviewed", "Revista"
        ACTIONED = "actioned", "Conta suspensa"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="reports_made", on_delete=models.CASCADE
    )
    target = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="reports_received", on_delete=models.CASCADE
    )
    job = models.ForeignKey("marketplace.Job", null=True, blank=True, on_delete=models.SET_NULL)
    reason = models.CharField(max_length=16, choices=Reason.choices)
    details = models.TextField(max_length=2000, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "denúncia"
        verbose_name_plural = "denúncias"
