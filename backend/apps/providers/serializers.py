from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.catalog.models import Category
from apps.catalog.serializers import CategoryChildSerializer
from apps.core.geo import LocationField
from apps.core.images import absolute_url

from .models import Offer, PortfolioPhoto, ProviderProfile


class OfferSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(
        slug_field="slug", queryset=Category.objects.filter(is_active=True)
    )

    class Meta:
        model = Offer
        fields = ["id", "category", "title", "description", "price_from", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class PortfolioPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioPhoto
        fields = ["id", "image", "caption", "created_at"]
        read_only_fields = ["id", "created_at"]


class ProviderCardSerializer(serializers.ModelSerializer):
    """Cartão nos resultados de pesquisa: tudo o que é preciso para confiar."""

    # Logótipo (empresa) ou foto de perfil (pessoa); null se não houver.
    avatar = serializers.SerializerMethodField()
    categories = CategoryChildSerializer(many=True, read_only=True)
    is_verified = serializers.BooleanField(read_only=True)
    distance_km = serializers.SerializerMethodField()
    price_from = serializers.SerializerMethodField()

    class Meta:
        model = ProviderProfile
        fields = [
            "id",
            "display_name",
            "kind",
            "avatar",
            "address_text",
            "categories",
            "is_verified",
            "rating_avg",
            "rating_count",
            "jobs_completed",
            "distance_km",
            "price_from",
        ]

    def get_avatar(self, obj) -> str | None:
        return absolute_url(self.context.get("request"), obj.photo)

    def get_distance_km(self, obj) -> float | None:
        distance = getattr(obj, "distance", None)
        return round(distance.km, 1) if distance is not None else None

    def get_price_from(self, obj) -> str | None:
        prices = [o.price_from for o in obj.offers.all() if o.is_active and o.price_from]
        return str(min(prices)) if prices else None


class ProviderDetailSerializer(ProviderCardSerializer):
    offers = serializers.SerializerMethodField()
    photos = PortfolioPhotoSerializer(many=True, read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    # Ponto exacto no mapa: só para empresas (morada comercial). Prestadores
    # individuais trabalham muitas vezes a partir de casa — esses mostram
    # apenas a zona (address_text) e a distância, nunca as coordenadas.
    map_location = serializers.SerializerMethodField()

    class Meta(ProviderCardSerializer.Meta):
        fields = ProviderCardSerializer.Meta.fields + [
            "user_id",
            "map_location",
            "bio",
            "radius_km",
            "is_available",
            "offers",
            "photos",
            "created_at",
        ]

    def get_map_location(self, obj) -> dict | None:
        if obj.kind != ProviderProfile.Kind.COMPANY or obj.location is None:
            return None
        return {"lat": round(obj.location.y, 6), "lng": round(obj.location.x, 6)}

    @extend_schema_field(OfferSerializer(many=True))
    def get_offers(self, obj):
        return OfferSerializer(obj.offers.filter(is_active=True), many=True).data


class MyProviderProfileSerializer(serializers.ModelSerializer):
    """O prestador a gerir o próprio perfil."""

    location = LocationField()
    categories = serializers.SlugRelatedField(
        slug_field="slug", many=True, queryset=Category.objects.filter(is_active=True)
    )
    is_verified = serializers.BooleanField(read_only=True)
    logo = serializers.ImageField(read_only=True)

    class Meta:
        model = ProviderProfile
        fields = [
            "id",
            "kind",
            "logo",
            "display_name",
            "bio",
            "categories",
            "location",
            "address_text",
            "radius_km",
            "is_available",
            "verification_status",
            "is_verified",
            "id_document",
            "selfie",
            "rating_avg",
            "rating_count",
            "jobs_completed",
        ]
        read_only_fields = [
            "id",
            "verification_status",
            "rating_avg",
            "rating_count",
            "jobs_completed",
        ]
        extra_kwargs = {"id_document": {"write_only": True}, "selfie": {"write_only": True}}

    def validate_categories(self, value):
        if not value:
            raise serializers.ValidationError("Escolhe pelo menos um serviço.")
        if len(value) > 10:
            raise serializers.ValidationError("No máximo 10 serviços.")
        return value

    def update(self, instance, validated_data):
        # Trocar os documentos volta a pôr o perfil em verificação.
        if {"id_document", "selfie"} & validated_data.keys():
            validated_data["verification_status"] = ProviderProfile.Verification.PENDING
        return super().update(instance, validated_data)
