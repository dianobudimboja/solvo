from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer

from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "conversation", "sender", "kind", "body", "created_at", "read_at"]
        read_only_fields = fields


class SendMessageSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=2000, trim_whitespace=True)


class ConversationSerializer(serializers.ModelSerializer):
    other = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread = serializers.IntegerField(read_only=True, default=0)
    request_title = serializers.CharField(source="request.title", default=None, read_only=True)

    class Meta:
        model = Conversation
        fields = [
            "id",
            "other",
            "role",
            "request",
            "request_title",
            "job",
            "last_message",
            "unread",
            "last_message_at",
        ]

    @extend_schema_field(PublicUserSerializer)
    def get_other(self, obj):
        user = self.context["request"].user
        return PublicUserSerializer(obj.other(user), context=self.context).data

    def get_role(self, obj) -> str:
        """O meu papel nesta conversa."""
        return "client" if self.context["request"].user.pk == obj.client_id else "provider"

    @extend_schema_field(MessageSerializer(allow_null=True))
    def get_last_message(self, obj):
        msg = obj.messages.order_by("-id").first()
        return MessageSerializer(msg).data if msg else None
