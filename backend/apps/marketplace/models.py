from django.conf import settings
from django.contrib.gis.db import models as gis
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.catalog.models import Category
from apps.core.models import TimeStampedModel
from apps.providers.models import Offer, ProviderProfile


class ServiceRequest(TimeStampedModel):
    """Uma necessidade publicada por um cliente ("preciso de manicure hoje")."""

    class Status(models.TextChoices):
        OPEN = "open", "Aberto"
        ASSIGNED = "assigned", "Atribuído"
        CANCELLED = "cancelled", "Cancelado"
        EXPIRED = "expired", "Expirado"

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="service_requests", on_delete=models.CASCADE
    )
    category = models.ForeignKey(Category, related_name="requests", on_delete=models.PROTECT)
    title = models.CharField(max_length=120)
    description = models.TextField(max_length=2000)
    location = gis.PointField(geography=True, srid=4326)
    address_text = models.CharField(max_length=160, blank=True)
    desired_date = models.DateTimeField(null=True, blank=True)
    budget = models.DecimalField(
        "orçamento (Kz)", max_digits=12, decimal_places=2, null=True, blank=True
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "pedido"
        verbose_name_plural = "pedidos"
        indexes = [models.Index(fields=["status", "category"])]

    def __str__(self) -> str:
        return self.title


class Proposal(TimeStampedModel):
    """A resposta de um prestador a um pedido: preço e disponibilidade."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        ACCEPTED = "accepted", "Aceite"
        REJECTED = "rejected", "Recusada"
        NOT_SELECTED = "not_selected", "Não escolhida"  # outra proposta foi aceite
        WITHDRAWN = "withdrawn", "Retirada"

    request = models.ForeignKey(ServiceRequest, related_name="proposals", on_delete=models.CASCADE)
    provider = models.ForeignKey(
        ProviderProfile, related_name="proposals", on_delete=models.CASCADE
    )
    price = models.DecimalField(
        "preço (Kz)", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    message = models.TextField(max_length=1000, blank=True)
    available_at = models.DateTimeField("disponível em", null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)

    class Meta:
        ordering = ["price", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "provider"], name="one_proposal_per_provider_per_request"
            )
        ]

    def __str__(self) -> str:
        return f"{self.provider} → {self.request} ({self.price} Kz)"


class Job(TimeStampedModel):
    """O serviço em si, do aceite à avaliação.

    Nasce de duas formas:
    - o cliente aceita uma proposta → começa em ``accepted``;
    - o cliente contrata directamente a partir do perfil → começa em
      ``requested`` e o prestador aceita ou recusa.
    """

    class Status(models.TextChoices):
        REQUESTED = "requested", "Pedido"
        ACCEPTED = "accepted", "Aceite"
        IN_PROGRESS = "in_progress", "Em curso"
        COMPLETED = "completed", "Concluído"
        DECLINED = "declined", "Recusado"
        CANCELLED = "cancelled", "Cancelado"

    # Estados em que o telefone de cada lado fica visível para o outro.
    CONTACT_VISIBLE = {Status.ACCEPTED, Status.IN_PROGRESS, Status.COMPLETED}
    ACTIVE = {Status.REQUESTED, Status.ACCEPTED, Status.IN_PROGRESS}

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="jobs_as_client", on_delete=models.PROTECT
    )
    provider = models.ForeignKey(ProviderProfile, related_name="jobs", on_delete=models.PROTECT)
    category = models.ForeignKey(Category, related_name="jobs", on_delete=models.PROTECT)
    request = models.OneToOneField(
        ServiceRequest, null=True, blank=True, related_name="job", on_delete=models.SET_NULL
    )
    proposal = models.OneToOneField(
        Proposal, null=True, blank=True, related_name="job", on_delete=models.SET_NULL
    )
    offer = models.ForeignKey(
        Offer, null=True, blank=True, related_name="jobs", on_delete=models.SET_NULL
    )
    description = models.TextField(max_length=2000, blank=True)
    location = gis.PointField(geography=True, srid=4326, null=True, blank=True)
    address_text = models.CharField(max_length=160, blank=True)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.REQUESTED)

    accepted_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, related_name="+", on_delete=models.SET_NULL
    )
    cancel_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "serviço"
        verbose_name_plural = "serviços"

    def __str__(self) -> str:
        return f"#{self.pk} {self.category} — {self.get_status_display()}"

    def is_party(self, user) -> bool:
        return user.pk in (self.client_id, self.provider.user_id)

    @property
    def contact_visible(self) -> bool:
        return self.status in self.CONTACT_VISIBLE


class Review(TimeStampedModel):
    """Avaliação mútua: uma por lado, só depois do serviço concluído."""

    job = models.ForeignKey(Job, related_name="reviews", on_delete=models.CASCADE)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="reviews_written", on_delete=models.CASCADE
    )
    target = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="reviews_received", on_delete=models.CASCADE
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(max_length=1000, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["job", "author"], name="one_review_per_side"),
            models.CheckConstraint(
                condition=Q(rating__gte=1, rating__lte=5), name="rating_between_1_and_5"
            ),
        ]
