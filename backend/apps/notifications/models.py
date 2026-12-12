from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Algo aconteceu que diz respeito a este utilizador.

    `link` é a rota da app a abrir ao tocar (ex.: "/job/12"), para a app não
    ter de adivinhar a partir do tipo.
    """

    class Kind(models.TextChoices):
        PROPOSAL_RECEIVED = "proposal_received", "Nova proposta"
        PROPOSAL_ACCEPTED = "proposal_accepted", "Proposta aceite"
        PROPOSAL_REJECTED = "proposal_rejected", "Proposta não aceite"
        JOB_REQUESTED = "job_requested", "Novo pedido de serviço"
        JOB_ACCEPTED = "job_accepted", "Serviço aceite"
        JOB_DECLINED = "job_declined", "Serviço recusado"
        JOB_STARTED = "job_started", "Serviço em curso"
        JOB_COMPLETED = "job_completed", "Serviço concluído"
        JOB_CANCELLED = "job_cancelled", "Serviço cancelado"
        REVIEW_RECEIVED = "review_received", "Nova avaliação"
        PROVIDER_VERIFIED = "provider_verified", "Perfil verificado"
        PROVIDER_REJECTED = "provider_rejected", "Verificação recusada"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="notifications", on_delete=models.CASCADE
    )
    kind = models.CharField(max_length=24, choices=Kind.choices)
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=240, blank=True)
    link = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user", "read_at"])]

    def __str__(self) -> str:
        return f"{self.user_id}: {self.title}"
