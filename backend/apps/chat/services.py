from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.core.phone import mask_phones

from .models import Conversation, Message


def group_name(conversation_id: int) -> str:
    return f"conversation_{conversation_id}"


def get_or_create_conversation(*, client, provider_user, request=None) -> Conversation:
    conversation, _ = Conversation.objects.get_or_create(
        client=client, provider_user=provider_user, request=request
    )
    return conversation


def contact_unlocked(conversation: Conversation) -> bool:
    """Há algum serviço aceite entre estas duas pessoas?"""
    from apps.marketplace.models import Job

    return Job.objects.filter(
        client_id=conversation.client_id,
        provider__user_id=conversation.provider_user_id,
        status__in=Job.CONTACT_VISIBLE,
    ).exists()


def _broadcast(message: Message) -> None:
    from .serializers import MessageSerializer

    layer = get_channel_layer()
    if layer is None:
        return
    payload = {"type": "chat.message", "message": MessageSerializer(message).data}
    transaction.on_commit(
        lambda: async_to_sync(layer.group_send)(group_name(message.conversation_id), payload)
    )


def _touch(conversation: Conversation) -> None:
    conversation.last_message_at = timezone.now()
    conversation.save(update_fields=["last_message_at", "updated_at"])


def send_message(*, conversation: Conversation, sender, body: str) -> Message:
    if sender.pk not in conversation.participant_ids():
        raise PermissionDenied("Não fazes parte desta conversa.")
    body = body.strip()
    # Antes do aceite, números de telefone ficam escondidos: protege os dois
    # lados e mantém o serviço registado na plataforma.
    if not contact_unlocked(conversation):
        body = mask_phones(body)
    message = Message.objects.create(conversation=conversation, sender=sender, body=body)
    _touch(conversation)
    _broadcast(message)
    return message


def post_system_message(conversation: Conversation, body: str) -> Message:
    message = Message.objects.create(conversation=conversation, kind=Message.Kind.SYSTEM, body=body)
    _touch(conversation)
    _broadcast(message)
    return message


def mark_read(*, conversation: Conversation, user) -> int:
    return (
        conversation.messages.filter(read_at__isnull=True)
        .exclude(sender=user)
        .update(read_at=timezone.now())
    )
