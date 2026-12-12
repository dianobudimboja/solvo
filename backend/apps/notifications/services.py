"""Criar notificações a partir dos acontecimentos do marketplace.

Cada função recebe o objecto do domínio e decide quem avisar e com que
texto — o código de negócio só chama `notify_*`, sem saber de textos.
As notificações são gravadas na mesma transacção que o acontecimento:
se a operação falhar, não fica nenhum aviso de algo que não aconteceu.
"""

from django.db.models import QuerySet
from django.utils import timezone

from .models import Notification

K = Notification.Kind


def notify(user, kind: str, title: str, body: str = "", link: str = "") -> Notification:
    return Notification.objects.create(
        user=user, kind=kind, title=title[:120], body=body[:240], link=link[:120]
    )


def mark_read(qs: QuerySet[Notification]) -> int:
    return qs.filter(read_at__isnull=True).update(read_at=timezone.now())


def _kz(value) -> str:
    return f"{int(value):,}".replace(",", " ") + " Kz"


# --- Pedidos e propostas ----------------------------------------------------


def proposal_received(proposal) -> None:
    request = proposal.request
    notify(
        request.client,
        K.PROPOSAL_RECEIVED,
        f"Nova proposta para {request.category.name}",
        f"{proposal.provider.display_name} · {_kz(proposal.price)}",
        f"/request/{request.pk}",
    )


def proposal_accepted(proposal, job) -> None:
    notify(
        proposal.provider.user,
        K.PROPOSAL_ACCEPTED,
        "A tua proposta foi aceite",
        f"{job.category.name} · {_kz(proposal.price)}. Os contactos já estão visíveis.",
        f"/job/{job.pk}",
    )


def proposal_rejected(proposal) -> None:
    notify(
        proposal.provider.user,
        K.PROPOSAL_REJECTED,
        "Proposta não aceite",
        f"O cliente escolheu outra opção para {proposal.request.category.name}.",
        "/work",
    )


# --- Serviços ---------------------------------------------------------------


def job_requested(job) -> None:
    notify(
        job.provider.user,
        K.JOB_REQUESTED,
        f"Novo pedido: {job.category.name}",
        f"{job.client.name or 'Um cliente'} quer contratar-te. Aceita ou recusa.",
        f"/job/{job.pk}",
    )


_CLIENT_UPDATES = {
    "accepted": (
        K.JOB_ACCEPTED,
        "{provider} aceitou o serviço",
        "{category}. Combina os detalhes na conversa.",
    ),
    "declined": (
        K.JOB_DECLINED,
        "{provider} não pode fazer este serviço",
        "Procura outro prestador ou publica um pedido.",
    ),
    "in_progress": (K.JOB_STARTED, "O serviço começou", "{provider} iniciou {category}."),
    "completed": (K.JOB_COMPLETED, "Serviço concluído", "Como correu? Avalia {provider}."),
}


def job_status_changed(job) -> None:
    """Avisa o cliente quando o prestador avança o serviço."""
    if job.status not in _CLIENT_UPDATES:
        return
    kind, title, body = _CLIENT_UPDATES[job.status]
    values = {"provider": job.provider.display_name, "category": job.category.name}
    notify(job.client, kind, title.format(**values), body.format(**values), f"/job/{job.pk}")


def job_cancelled(job, by) -> None:
    """Avisa o outro lado."""
    if by.pk == job.client_id:
        other, who = job.provider.user, job.client.name or "O cliente"
    else:
        other, who = job.client, job.provider.display_name
    notify(
        other,
        K.JOB_CANCELLED,
        "Serviço cancelado",
        f"{who} cancelou {job.category.name}.",
        f"/job/{job.pk}",
    )


def review_received(review) -> None:
    stars = "★" * review.rating
    notify(
        review.target,
        K.REVIEW_RECEIVED,
        f"Nova avaliação: {stars}",
        (review.comment or review.job.category.name)[:200],
        f"/job/{review.job_id}",
    )


# --- Verificação ------------------------------------------------------------


def provider_verification(profile) -> None:
    if profile.verification_status == "verified":
        notify(
            profile.user,
            K.PROVIDER_VERIFIED,
            "O teu perfil foi verificado",
            "Já apareces nas pesquisas e podes responder a pedidos.",
            "/work",
        )
    elif profile.verification_status == "rejected":
        notify(
            profile.user,
            K.PROVIDER_REJECTED,
            "Verificação recusada",
            "Revê as fotos do BI e da selfie e envia de novo.",
            "/provider-setup",
        )
