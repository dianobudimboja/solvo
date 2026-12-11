from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Report


class ReportSerializer(serializers.ModelSerializer):
    target = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all())

    class Meta:
        model = Report
        fields = ["id", "target", "job", "reason", "details", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]

    def validate(self, attrs):
        if attrs["target"] == self.context["request"].user:
            raise serializers.ValidationError("Não te podes denunciar a ti próprio.")
        return attrs
