from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer
from apps.catalog.models import Category
from apps.catalog.serializers import CategoryChildSerializer
from apps.core.geo import LocationField
from apps.providers.models import Offer, ProviderProfile
from apps.providers.serializers import ProviderCardSerializer

from .models import Job, Proposal, Review, ServiceRequest

ACTIVE_CATEGORY = Category.objects.filter(is_active=True)


class ServiceRequestSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(slug_field="slug", queryset=ACTIVE_CATEGORY)
    category_detail = CategoryChildSerializer(source="category", read_only=True)
    location = LocationField()
    client = PublicUserSerializer(read_only=True)
    proposals_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = ServiceRequest
        fields = [
            "id",
            "client",
            "category",
            "category_detail",
            "title",
            "description",
            "location",
            "address_text",
            "desired_date",
            "budget",
            "status",
            "proposals_count",
            "created_at",
        ]
        read_only_fields = ["id", "client", "status", "created_at"]

    def validate_category(self, value):
        if value.parent_id is None:
            raise serializers.ValidationError("Escolhe um serviço concreto, não só a área.")
        return value


class NearbyRequestSerializer(ServiceRequestSerializer):
    """O que um prestador vê no feed: sem a localização exacta do cliente."""

    distance_km = serializers.SerializerMethodField()
    already_proposed = serializers.BooleanField(read_only=True, default=False)

    class Meta(ServiceRequestSerializer.Meta):
        fields = [f for f in ServiceRequestSerializer.Meta.fields if f != "location"] + [
            "distance_km",
            "already_proposed",
        ]

    def get_distance_km(self, obj) -> float | None:
        d = getattr(obj, "distance", None)
        return round(d.km, 1) if d is not None else None


class ProposalSerializer(serializers.ModelSerializer):
    provider = ProviderCardSerializer(read_only=True)
    request_title = serializers.CharField(source="request.title", read_only=True)

    class Meta:
        model = Proposal
        fields = [
            "id",
            "request",
            "request_title",
            "provider",
            "price",
            "message",
            "available_at",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "request", "request_title", "provider", "status", "created_at"]


class ReviewSerializer(serializers.ModelSerializer):
    author = PublicUserSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ["id", "job", "author", "rating", "comment", "created_at"]
        read_only_fields = ["id", "job", "author", "created_at"]


class ContactSerializer(serializers.Serializer):
    name = serializers.CharField()
    phone = serializers.CharField()


class JobSerializer(serializers.ModelSerializer):
    client = PublicUserSerializer(read_only=True)
    provider = ProviderCardSerializer(read_only=True)
    category = CategoryChildSerializer(read_only=True)
    location = LocationField(read_only=True)
    my_role = serializers.SerializerMethodField()
    contact = serializers.SerializerMethodField()
    actions = serializers.SerializerMethodField()
    my_review = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            "id",
            "status",
            "client",
            "provider",
            "category",
            "request",
            "offer",
            "description",
            "location",
            "address_text",
            "scheduled_for",
            "price",
            "my_role",
            "contact",
            "actions",
            "my_review",
            "accepted_at",
            "started_at",
            "completed_at",
            "cancelled_at",
            "cancel_reason",
            "created_at",
        ]

    def _user(self):
        return self.context["request"].user

    def get_my_role(self, obj) -> str:
        return "client" if self._user().pk == obj.client_id else "provider"

    @extend_schema_field(ContactSerializer(allow_null=True))
    def get_contact(self, obj):
        """Telefone do outro lado, só depois do aceite."""
        if not obj.contact_visible:
            return None
        other = obj.provider.user if self._user().pk == obj.client_id else obj.client
        return {"name": str(other), "phone": other.contact_number}

    def get_actions(self, obj) -> list[str]:
        """Acções que este utilizador pode fazer agora (a app mostra só estas)."""
        S = Job.Status
        is_provider = self._user().pk == obj.provider.user_id
        actions = []
        if obj.status == S.REQUESTED and is_provider:
            actions += ["accept", "decline"]
        if obj.status == S.ACCEPTED and is_provider:
            actions.append("start")
        if obj.status == S.IN_PROGRESS and is_provider:
            actions.append("complete")
        if obj.status in (S.REQUESTED, S.ACCEPTED):
            actions.append("cancel")
        if obj.status == S.COMPLETED and self.get_my_review(obj) is None:
            actions.append("review")
        return actions

    @extend_schema_field(ReviewSerializer(allow_null=True))
    def get_my_review(self, obj):
        review = next((r for r in obj.reviews.all() if r.author_id == self._user().pk), None)
        return ReviewSerializer(review).data if review else None


class DirectHireSerializer(serializers.Serializer):
    provider = serializers.PrimaryKeyRelatedField(queryset=ProviderProfile.objects.all())
    category = serializers.SlugRelatedField(slug_field="slug", queryset=ACTIVE_CATEGORY)
    offer = serializers.PrimaryKeyRelatedField(
        queryset=Offer.objects.filter(is_active=True), required=False, allow_null=True
    )
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    location = LocationField(required=False, allow_null=True)
    address_text = serializers.CharField(max_length=160, required=False, allow_blank=True)
    scheduled_for = serializers.DateTimeField(required=False, allow_null=True)


class CancelSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=200, required=False, allow_blank=True)
