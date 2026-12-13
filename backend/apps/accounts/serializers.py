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


class _OneIdentifier(serializers.Serializer):
    """Telefone OU email (exactamente um)."""

    phone = PhoneField(required=False)
    email = serializers.EmailField(required=False)

    def validate_email(self, value: str) -> str:
        return value.strip().lower()

    def validate(self, attrs):
        if bool(attrs.get("phone")) == bool(attrs.get("email")):
            raise serializers.ValidationError("Indica o número de telefone ou o email.")
        return attrs


class OTPRequestSerializer(_OneIdentifier):
    pass


class OTPVerifySerializer(_OneIdentifier):
    code = serializers.RegexField(r"^\d{4,8}$")


class UserSerializer(serializers.ModelSerializer):
    is_provider = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "phone", "email", "contact_phone", "name", "avatar", "is_provider", "created_at",
        ]  # fmt: skip
        # A foto só muda por /me/avatar/, onde é validada e limpa. O telefone e o
        # email de login só mudam por código (são identidade), nunca por PATCH.
        read_only_fields = ["id", "phone", "email", "avatar", "is_provider", "created_at"]

    def validate_contact_phone(self, value: str) -> str:
        if not value:
            return ""
        try:
            return normalize_phone(value)
        except InvalidPhone as exc:
            raise serializers.ValidationError(str(exc)) from exc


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
