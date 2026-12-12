from django.db.models import Count, Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Conversation
from .serializers import ConversationSerializer, MessageSerializer, SendMessageSerializer
from .services import mark_read, send_message


class ConversationViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Conversas do utilizador. Mensagens novas: WebSocket ou ``?after=<id>``."""

    serializer_class = ConversationSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Conversation.objects.none()
        user = self.request.user
        return (
            Conversation.objects.filter(Q(client=user) | Q(provider_user=user))
            .select_related(
                "client__provider_profile", "provider_user__provider_profile", "request"
            )
            .annotate(
                unread=Count(
                    "messages",
                    filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=user),
                )
            )
        )

    @extend_schema(
        methods=["GET"],
        parameters=[
            OpenApiParameter("after", OpenApiTypes.INT, description="Só mensagens com id maior")
        ],
        responses=MessageSerializer(many=True),
    )
    @extend_schema(methods=["POST"], request=SendMessageSerializer, responses=MessageSerializer)
    @action(detail=True, methods=["get", "post"])
    def messages(self, request, pk=None):
        conversation = self.get_object()
        if request.method == "POST":
            body = SendMessageSerializer(data=request.data)
            body.is_valid(raise_exception=True)
            message = send_message(
                conversation=conversation, sender=request.user, body=body.validated_data["body"]
            )
            return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)

        qs = conversation.messages.all()
        after = request.query_params.get("after")
        if after and after.isdigit():
            qs = qs.filter(id__gt=int(after))
        else:
            qs = qs.order_by("-id")[:50]
            qs = sorted(qs, key=lambda m: m.id)
        mark_read(conversation=conversation, user=request.user)
        return Response(MessageSerializer(qs, many=True).data)
