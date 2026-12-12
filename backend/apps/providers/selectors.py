"""Consultas de prestadores, incluindo a pesquisa geográfica.

A pesquisa devolve prestadores cuja área de actuação cobre o cliente:
distância(cliente, prestador) ≤ raio do prestador e ≤ raio da pesquisa.
O índice espacial (GiST) que o Django cria no ``location`` acelera o
``dwithin``; a ordenação por distância usa o mesmo cálculo em metros.
"""

from django.conf import settings
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.db.models import F, Q, QuerySet

from apps.catalog.models import Category
from apps.core.search import search_terms

from .models import ProviderProfile


def category_filter(category: Category) -> Q:
    """Prestadores que cobrem esta categoria.

    - serviço: quem o tem ou quem tem a vertical dele;
    - vertical: quem a tem ou quem tem algum serviço dela.
    """
    if category.parent_id:
        return Q(categories=category) | Q(categories=category.parent_id)
    return Q(categories=category) | Q(categories__parent=category)


def visible_providers() -> QuerySet[ProviderProfile]:
    qs = ProviderProfile.objects.filter(user__is_active=True, is_available=True)
    if settings.PROVIDER_REQUIRE_VERIFICATION:
        qs = qs.filter(verification_status=ProviderProfile.Verification.VERIFIED)
    return qs


def search_providers(
    *,
    point: Point,
    radius_km: float,
    category: Category | None = None,
    text: str = "",
    order: str = "distance",
) -> QuerySet[ProviderProfile]:
    radius_km = min(float(radius_km), settings.SEARCH_MAX_RADIUS_KM)
    qs = visible_providers().filter(location__dwithin=(point, D(km=radius_km)))
    if category is not None:
        qs = qs.filter(category_filter(category))
    for term in search_terms(text):
        qs = qs.filter(
            Q(display_name__unaccent__icontains=term)
            | Q(bio__unaccent__icontains=term)
            | Q(offers__title__unaccent__icontains=term)
            | Q(categories__name__unaccent__icontains=term)
            | Q(categories__parent__name__unaccent__icontains=term)
        )
    qs = (
        qs.annotate(distance=Distance("location", point))
        # A área de actuação do prestador tem de chegar ao cliente.
        .filter(distance__lte=F("radius_km") * 1000)
        .distinct()
        .select_related("user")
        .prefetch_related("categories")
    )
    if order == "rating":
        return qs.order_by("-rating_avg", "-rating_count", "distance")
    return qs.order_by("distance", "-rating_avg")
