from django.db.models import Q

from apps.chat.models import Message
from apps.marketplace.models import Job, Proposal, ServiceRequest
from apps.marketplace.selectors import nearby_requests


def badge_counts(user) -> dict[str, int]:
    """Números para os pontos vermelhos da app. Contam coisas que pedem atenção.

    - notifications: avisos por ler (sino);
    - messages: mensagens dos outros (ou do sistema) por ler;
    - requests: propostas à espera de resposta nos meus pedidos abertos;
    - work: serviços para aceitar + pedidos novos na minha zona a que ainda
      não respondi, desde a última vez que abri "Trabalho".
    """
    counts = {
        "notifications": user.notifications.filter(read_at__isnull=True).count(),
        "messages": Message.objects.filter(
            Q(conversation__client=user) | Q(conversation__provider_user=user),
            read_at__isnull=True,
        )
        .exclude(sender=user)
        .count(),
        "requests": Proposal.objects.filter(
            request__client=user,
            request__status=ServiceRequest.Status.OPEN,
            status=Proposal.Status.PENDING,
        ).count(),
        "work": 0,
    }
    provider = getattr(user, "provider_profile", None)
    if provider is not None and provider.can_work:
        to_accept = Job.objects.filter(provider=provider, status=Job.Status.REQUESTED).count()
        new_requests = nearby_requests(provider).filter(already_proposed=False)
        if provider.work_seen_at:
            new_requests = new_requests.filter(created_at__gt=provider.work_seen_at)
        counts["work"] = to_accept + new_requests.count()
    return counts
