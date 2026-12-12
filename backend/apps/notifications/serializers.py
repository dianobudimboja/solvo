from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "body", "link", "created_at", "is_read"]

    def get_is_read(self, obj) -> bool:
        return obj.read_at is not None


class BadgesSerializer(serializers.Serializer):
    notifications = serializers.IntegerField()
    messages = serializers.IntegerField()
    requests = serializers.IntegerField()
    work = serializers.IntegerField()


class SeenSerializer(serializers.Serializer):
    tab = serializers.ChoiceField(choices=["work"])
