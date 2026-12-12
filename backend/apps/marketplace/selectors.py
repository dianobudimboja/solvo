from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from django.db.models import Count, Exists, OuterRef, Q, QuerySet

from .models import Proposal, ServiceRequest


def nearby_requests(provider) -> QuerySet[ServiceRequest]:
    """Pedidos abertos na zona do prestador e nos seus serviços.

    Usado no feed "Trabalho" e no contador de pedidos novos do separador.
    """
    my_categories = provider.categories.all()
    mine = Proposal.objects.filter(request=OuterRef("pk"), provider=provider)
    return (
        ServiceRequest.objects.filter(status=ServiceRequest.Status.OPEN)
        .exclude(client_id=provider.user_id)
        .filter(Q(category__in=my_categories) | Q(category__parent__in=my_categories))
        .filter(location__dwithin=(provider.location, D(km=provider.radius_km)))
        .annotate(distance=Distance("location", provider.location))
        .annotate(already_proposed=Exists(mine))
        .annotate(proposals_count=Count("proposals"))
        .select_related("category", "client")
        .distinct()
        .order_by("distance", "-created_at")
    )
