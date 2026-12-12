from rest_framework import serializers

from apps.core.images import absolute_url
from apps.core.phone import InvalidPhone, normalize_phone

from .models import User


class PhoneField(serializers.CharField):
    def to_internal_value(self, data):
        try:
            return normalize_phone(super().to_internal_value(data))
        except InvalidPhone as exc:
            raise serializers.ValidationError(str(exc)) from exc


class OTPRequestSerializer(serializers.Serializer):
    phone = PhoneField()


class OTPVerifySerializer(serializers.Serializer):
    phone = PhoneField()
    code = serializers.RegexField(r"^\d{4,8}$")


class UserSerializer(serializers.ModelSerializer):
    is_provider = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "phone", "name", "avatar", "is_provider", "created_at"]
        # A foto só muda por /me/avatar/, onde é validada e limpa.
        read_only_fields = ["id", "phone", "avatar", "is_provider", "created_at"]


class PublicUserSerializer(serializers.ModelSerializer):
    """O que um utilizador vê de outro: nunca o telefone.

    `avatar` é a imagem pública: se for uma empresa com logótipo, o logótipo.
    """

    avatar = serializers.SerializerMethodField()

    def get_avatar(self, obj) -> str | None:
        profile = getattr(obj, "provider_profile", None)
        image = profile.photo if profile is not None else (obj.avatar or None)
        return absolute_url(self.context.get("request"), image)

    class Meta:
        model = User
        fields = ["id", "name", "avatar"]
