from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import TimeStampedModel


class Conversation(TimeStampedModel):
    """Conversa entre um cliente e um prestador, opcionalmente sobre um pedido."""

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="client_conversations", on_delete=models.CASCADE
    )
    provider_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="provider_conversations", on_delete=models.CASCADE
    )
    request = models.ForeignKey(
        "marketplace.ServiceRequest",
        null=True,
        blank=True,
        related_name="conversations",
        on_delete=models.SET_NULL,
    )
    job = models.ForeignKey(
        "marketplace.Job",
        null=True,
        blank=True,
        related_name="conversations",
        on_delete=models.SET_NULL,
    )
    last_message_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-last_message_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["client", "provider_user", "request"], name="one_conversation_per_request"
            ),
            models.UniqueConstraint(
                fields=["client", "provider_user"],
                condition=Q(request__isnull=True),
                name="one_direct_conversation",
            ),
        ]

    def participant_ids(self) -> set[int]:
        return {self.client_id, self.provider_user_id}

    def other(self, user):
        return self.provider_user if user.pk == self.client_id else self.client


class Message(models.Model):
    class Kind(models.TextChoices):
        TEXT = "text", "Texto"
        SYSTEM = "system", "Sistema"

    conversation = models.ForeignKey(
        Conversation, related_name="messages", on_delete=models.CASCADE
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, related_name="+", on_delete=models.SET_NULL
    )
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.TEXT)
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.body[:40]
