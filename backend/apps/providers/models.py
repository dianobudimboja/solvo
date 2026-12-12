from django.conf import settings
from django.contrib.gis.db import models as gis
from django.core.files.storage import storages
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.catalog.models import Category
from apps.core.models import TimeStampedModel


def private_storage():
    """BI e selfie nunca ficam num bucket público."""
    return storages["private"]


class ProviderProfile(TimeStampedModel):
    """O lado prestador de uma conta. Individual ou empresa, tratados por igual."""

    class Kind(models.TextChoices):
        INDIVIDUAL = "individual", "Individual"
        COMPANY = "company", "Empresa"

    class Verification(models.TextChoices):
        PENDING = "pending", "Pendente"
        VERIFIED = "verified", "Verificado"
        REJECTED = "rejected", "Rejeitado"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, related_name="provider_profile", on_delete=models.CASCADE
    )
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.INDIVIDUAL)
    display_name = models.CharField("nome público", max_length=120)
    bio = models.TextField(blank=True, max_length=1000)
    categories = models.ManyToManyField(Category, related_name="providers")
    location = gis.PointField(geography=True, srid=4326)
    address_text = models.CharField(
        "zona", max_length=160, blank=True, help_text="Ex.: Talatona, Luanda"
    )
    radius_km = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(50)]
    )
    is_available = models.BooleanField("disponível", default=True)
    # Logótipo da empresa (só faz sentido para kind=company). Processado em
    # apps.core.images: JPEG 512×512, sem metadados.
    logo = models.ImageField("logótipo", upload_to="logos/", blank=True)

    # Verificação manual pela equipa (BI + selfie).
    verification_status = models.CharField(
        max_length=10, choices=Verification.choices, default=Verification.PENDING
    )
    # Documentos de identidade: armazenamento PRIVADO (URLs assinados, 10 min).
    id_document = models.ImageField(upload_to="verification/", blank=True, storage=private_storage)
    selfie = models.ImageField(upload_to="verification/", blank=True, storage=private_storage)
    verified_at = models.DateTimeField(null=True, blank=True)
    # Última vez que abriu o separador "Trabalho": pedidos mais novos contam
    # como novos no contador.
    work_seen_at = models.DateTimeField(null=True, blank=True)

    # Contadores desnormalizados, actualizados em apps.marketplace.services.
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    rating_count = models.PositiveIntegerField(default=0)
    jobs_completed = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "prestador"
        verbose_name_plural = "prestadores"
        indexes = [gis.Index(fields=["verification_status", "is_available"])]

    def __str__(self) -> str:
        return self.display_name

    @property
    def is_verified(self) -> bool:
        return self.verification_status == self.Verification.VERIFIED

    @property
    def photo(self):
        """Imagem pública do prestador: logótipo da empresa ou foto da pessoa."""
        if self.kind == self.Kind.COMPANY and self.logo:
            return self.logo
        return self.user.avatar or None

    @property
    def can_work(self) -> bool:
        return self.is_verified or not settings.PROVIDER_REQUIRE_VERIFICATION

    def covers_category(self, category: Category) -> bool:
        """Um prestador de uma vertical cobre todos os serviços dela."""
        return self.categories.filter(Q(pk=category.pk) | Q(pk=category.parent_id)).exists()


class Offer(TimeStampedModel):
    """Um serviço publicado pelo prestador, com preço de referência."""

    provider = models.ForeignKey(ProviderProfile, related_name="offers", on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name="offers", on_delete=models.PROTECT)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True, max_length=1000)
    price_from = models.DecimalField(
        "preço desde (Kz)", max_digits=12, decimal_places=2, null=True, blank=True
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "serviço oferecido"
        verbose_name_plural = "serviços oferecidos"

    def __str__(self) -> str:
        return self.title


class PortfolioPhoto(TimeStampedModel):
    provider = models.ForeignKey(ProviderProfile, related_name="photos", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="portfolio/")
    caption = models.CharField(max_length=140, blank=True)

    class Meta:
        ordering = ["-created_at"]
