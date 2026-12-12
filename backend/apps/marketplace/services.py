"""Regras de negócio do marketplace.

Toda a mudança de estado passa por aqui, nunca directamente pelas views,
para que as regras (quem pode fazer o quê, em que estado) vivam num só
sítio e sejam testáveis sem HTTP.
"""

from django.contrib.gis.db.models.functions import Distance
from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.chat.services import get_or_create_conversation, post_system_message
from apps.notifications import services as notifications
from apps.providers.models import Offer, ProviderProfile

from .models import Job, Proposal, Review, ServiceRequest

S = Job.Status


def _require_can_work(provider: ProviderProfile) -> None:
    if not provider.user.is_active:
        raise PermissionDenied("Conta suspensa.")
    if not provider.can_work:
        raise PermissionDenied("O teu perfil ainda está em verificação.")


# --- Pedidos e propostas ----------------------------------------------------


def submit_proposal(
    *, provider: ProviderProfile, request: ServiceRequest, price, message="", available_at=None
) -> Proposal:
    _require_can_work(provider)
    if request.client_id == provider.user_id:
        raise ValidationError("Não podes responder ao teu próprio pedido.")
    if request.status != ServiceRequest.Status.OPEN:
        raise ValidationError("Este pedido já não aceita propostas.")
    if not provider.covers_category(request.category):
        raise ValidationError("Este pedido não é de um serviço que ofereces.")
    distance_m = (
        ProviderProfile.objects.filter(pk=provider.pk)
        .annotate(d=Distance("location", request.location))
        .values_list("d", flat=True)
        .get()
    )
    if distance_m.m > provider.radius_km * 1000:
        raise ValidationError("Este pedido está fora da tua zona de actuação.")
    if Proposal.objects.filter(request=request, provider=provider).exists():
        raise ValidationError("Já enviaste uma proposta para este pedido.")

    with transaction.atomic():
        proposal = Proposal.objects.create(
            request=request,
            provider=provider,
            price=price,
            message=message,
            available_at=available_at,
        )
        conversation = get_or_create_conversation(
            client=request.client, provider_user=provider.user, request=request
        )
        post_system_message(conversation, f"Nova proposta: {price} Kz.")
        notifications.proposal_received(proposal)
    return proposal


@transaction.atomic
def accept_proposal(*, client, proposal: Proposal) -> Job:
    request = ServiceRequest.objects.select_for_update().get(pk=proposal.request_id)
    proposal = Proposal.objects.select_for_update().get(pk=proposal.pk)
    if request.client_id != client.pk:
        raise PermissionDenied("Só quem publicou o pedido pode aceitar propostas.")
    if request.status != ServiceRequest.Status.OPEN:
        raise ValidationError("Este pedido já não está aberto.")
    if proposal.status != Proposal.Status.PENDING:
        raise ValidationError("Esta proposta já não está disponível.")
    _require_can_work(proposal.provider)

    now = timezone.now()
    proposal.status = Proposal.Status.ACCEPTED
    proposal.save(update_fields=["status", "updated_at"])
    request.proposals.filter(status=Proposal.Status.PENDING).exclude(pk=proposal.pk).update(
        status=Proposal.Status.NOT_SELECTED, updated_at=now
    )
    request.status = ServiceRequest.Status.ASSIGNED
    request.save(update_fields=["status", "updated_at"])

    job = Job.objects.create(
        client=client,
        provider=proposal.provider,
        category=request.category,
        request=request,
        proposal=proposal,
        description=request.description,
        location=request.location,
        address_text=request.address_text,
        scheduled_for=proposal.available_at or request.desired_date,
        price=proposal.price,
        status=S.ACCEPTED,
        accepted_at=now,
    )
    conversation = get_or_create_conversation(
        client=client, provider_user=proposal.provider.user, request=request
    )
    conversation.job = job
    conversation.save(update_fields=["job"])
    post_system_message(conversation, "Proposta aceite. Os contactos estão agora visíveis.")
    notifications.proposal_accepted(proposal, job)
    return job


def reject_proposal(*, client, proposal: Proposal) -> Proposal:
    if proposal.request.client_id != client.pk:
        raise PermissionDenied("Só quem publicou o pedido pode recusar propostas.")
    if proposal.status != Proposal.Status.PENDING:
        raise ValidationError("Esta proposta já não está pendente.")
    proposal.status = Proposal.Status.REJECTED
    proposal.save(update_fields=["status", "updated_at"])
    notifications.proposal_rejected(proposal)
    return proposal


def withdraw_proposal(*, provider: ProviderProfile, proposal: Proposal) -> Proposal:
    if proposal.provider_id != provider.pk:
        raise PermissionDenied("Esta proposta não é tua.")
    if proposal.status != Proposal.Status.PENDING:
        raise ValidationError("Só podes retirar propostas pendentes.")
    proposal.status = Proposal.Status.WITHDRAWN
    proposal.save(update_fields=["status", "updated_at"])
    return proposal


def cancel_request(*, client, request: ServiceRequest) -> ServiceRequest:
    if request.client_id != client.pk:
        raise PermissionDenied("Este pedido não é teu.")
    if request.status != ServiceRequest.Status.OPEN:
        raise ValidationError("Só podes cancelar pedidos abertos. Cancela o serviço em curso.")
    with transaction.atomic():
        request.status = ServiceRequest.Status.CANCELLED
        request.save(update_fields=["status", "updated_at"])
        request.proposals.filter(status=Proposal.Status.PENDING).update(
            status=Proposal.Status.NOT_SELECTED
        )
    return request


# --- Contratação directa e ciclo do serviço --------------------------------


def direct_hire(
    *,
    client,
    provider: ProviderProfile,
    category,
    offer: Offer | None = None,
    description="",
    location=None,
    address_text="",
    scheduled_for=None,
) -> Job:
    _require_can_work(provider)
    if provider.user_id == client.pk:
        raise ValidationError("Não te podes contratar a ti próprio.")
    if offer is not None and offer.provider_id != provider.pk:
        raise ValidationError("Esse serviço não pertence a este prestador.")
    if not provider.covers_category(category):
        raise ValidationError("Este prestador não oferece esse serviço.")
    with transaction.atomic():
        job = Job.objects.create(
            client=client,
            provider=provider,
            category=category,
            offer=offer,
            description=description,
            location=location,
            address_text=address_text,
            scheduled_for=scheduled_for,
            price=offer.price_from if offer else None,
            status=S.REQUESTED,
        )
        conversation = get_or_create_conversation(client=client, provider_user=provider.user)
        conversation.job = job
        conversation.save(update_fields=["job"])
        post_system_message(conversation, f"Novo pedido de serviço: {category.name}.")
        notifications.job_requested(job)
    return job


def _transition(
    job: Job, user, *, allowed_from: set, to: str, provider_only=False, stamp: str | None = None
) -> Job:
    if not job.is_party(user):
        raise PermissionDenied("Não fazes parte deste serviço.")
    if provider_only and user.pk != job.provider.user_id:
        raise PermissionDenied("Só o prestador pode fazer isto.")
    if job.status not in allowed_from:
        raise ValidationError(
            f"Não é possível passar de '{job.get_status_display()}' para '{S(to).label}'."
        )
    job.status = to
    fields = ["status", "updated_at"]
    if stamp:
        setattr(job, stamp, timezone.now())
        fields.append(stamp)
    job.save(update_fields=fields)
    notifications.job_status_changed(job)
    return job


def accept_job(*, user, job: Job) -> Job:
    return _transition(
        job,
        user,
        allowed_from={S.REQUESTED},
        to=S.ACCEPTED,
        provider_only=True,
        stamp="accepted_at",
    )


def decline_job(*, user, job: Job) -> Job:
    return _transition(job, user, allowed_from={S.REQUESTED}, to=S.DECLINED, provider_only=True)


def start_job(*, user, job: Job) -> Job:
    return _transition(
        job,
        user,
        allowed_from={S.ACCEPTED},
        to=S.IN_PROGRESS,
        provider_only=True,
        stamp="started_at",
    )


@transaction.atomic
def complete_job(*, user, job: Job) -> Job:
    job = _transition(
        job,
        user,
        allowed_from={S.IN_PROGRESS},
        to=S.COMPLETED,
        provider_only=True,
        stamp="completed_at",
    )
    provider = ProviderProfile.objects.select_for_update().get(pk=job.provider_id)
    provider.jobs_completed = provider.jobs.filter(status=S.COMPLETED).count()
    provider.save(update_fields=["jobs_completed"])
    return job


@transaction.atomic
def cancel_job(*, user, job: Job, reason: str = "") -> Job:
    """Qualquer lado cancela antes de o serviço começar.

    Se o prestador cancela um serviço que veio de um pedido, o pedido volta
    a abrir e as outras propostas voltam a ficar disponíveis.
    """
    job = _transition(
        job, user, allowed_from={S.REQUESTED, S.ACCEPTED}, to=S.CANCELLED, stamp="cancelled_at"
    )
    job.cancelled_by = user
    job.cancel_reason = reason[:200]
    job.save(update_fields=["cancelled_by", "cancel_reason"])
    notifications.job_cancelled(job, by=user)

    if job.request_id:
        request = job.request
        if user.pk == job.provider.user_id:
            request.status = ServiceRequest.Status.OPEN
            request.proposals.filter(status=Proposal.Status.NOT_SELECTED).update(
                status=Proposal.Status.PENDING
            )
            if job.proposal_id:
                Proposal.objects.filter(pk=job.proposal_id).update(status=Proposal.Status.WITHDRAWN)
            # O pedido fica livre para um novo serviço.
            job.request = None
            job.save(update_fields=["request"])
        else:
            request.status = ServiceRequest.Status.CANCELLED
        request.save(update_fields=["status", "updated_at"])
    return job


# --- Avaliações -------------------------------------------------------------


@transaction.atomic
def leave_review(*, user, job: Job, rating: int, comment: str = "") -> Review:
    if not job.is_party(user):
        raise PermissionDenied("Não fazes parte deste serviço.")
    if job.status != S.COMPLETED:
        raise ValidationError("Só podes avaliar depois de o serviço estar concluído.")
    if Review.objects.filter(job=job, author=user).exists():
        raise ValidationError("Já avaliaste este serviço.")
    provider_user = job.provider.user
    target = provider_user if user.pk == job.client_id else job.client
    review = Review.objects.create(
        job=job, author=user, target=target, rating=rating, comment=comment
    )
    notifications.review_received(review)
    if target.pk == provider_user.pk:
        stats = Review.objects.filter(target=provider_user).aggregate(
            avg=Avg("rating"), n=Count("id")
        )
        ProviderProfile.objects.filter(pk=job.provider_id).update(
            rating_avg=round(stats["avg"], 2), rating_count=stats["n"]
        )
    return review
