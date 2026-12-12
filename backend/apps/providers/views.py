from django.conf import settings
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, mixins, permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.views import ImageUploadSerializer
from apps.catalog.models import Category
from apps.core.geo import make_point, validate_angola
from apps.core.images import process_profile_image, replace_image

from .models import Offer, PortfolioPhoto, ProviderProfile
from .selectors import search_providers, visible_providers
from .serializers import (
    MyProviderProfileSerializer,
    OfferSerializer,
    PortfolioPhotoSerializer,
    ProviderCardSerializer,
    ProviderDetailSerializer,
)


class SearchParams(serializers.Serializer):
    lat = serializers.FloatField()
    lng = serializers.FloatField()
    radius_km = serializers.FloatField(required=False, min_value=1)
    category = serializers.SlugField(required=False)
    q = serializers.CharField(required=False, max_length=80)
    order = serializers.ChoiceField(choices=["distance", "rating"], required=False)

    def validate(self, attrs):
        validate_angola(attrs["lat"], attrs["lng"])
        return attrs


class ProviderViewSet(viewsets.ReadOnlyModelViewSet):
    """Pesquisa e perfil público de prestadores. Aberto sem login."""

    permission_classes = [permissions.AllowAny]

    def get_serializer_class(self):
        return ProviderDetailSerializer if self.action == "retrieve" else ProviderCardSerializer

    def get_queryset(self):
        return (
            visible_providers()
            .select_related("user")
            .prefetch_related("categories", "offers", "photos")
        )

    @extend_schema(
        parameters=[
            OpenApiParameter("lat", OpenApiTypes.FLOAT, required=True),
            OpenApiParameter("lng", OpenApiTypes.FLOAT, required=True),
            OpenApiParameter("radius_km", OpenApiTypes.FLOAT),
            OpenApiParameter("category", OpenApiTypes.STR, description="slug"),
            OpenApiParameter("q", OpenApiTypes.STR),
            OpenApiParameter("order", OpenApiTypes.STR, enum=["distance", "rating"]),
        ]
    )
    def list(self, request, *args, **kwargs):
        params = SearchParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        data = params.validated_data
        category = None
        if data.get("category"):
            category = Category.objects.filter(slug=data["category"], is_active=True).first()
            if category is None:
                raise ValidationError({"category": "Categoria desconhecida."})
        qs = search_providers(
            point=make_point(data["lat"], data["lng"]),
            radius_km=data.get("radius_km", settings.SEARCH_DEFAULT_RADIUS_KM),
            category=category,
            text=data.get("q", ""),
            order=data.get("order", "distance"),
        ).prefetch_related("offers")
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class MyProviderProfileView(generics.GenericAPIView):
    """GET/PATCH do próprio perfil de prestador; POST para se tornar prestador."""

    serializer_class = MyProviderProfileSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_object(self):
        profile = getattr(self.request.user, "provider_profile", None)
        if profile is None:
            raise NotFound("Ainda não tens perfil de prestador.")
        return profile

    def get(self, request):
        return Response(self.get_serializer(self.get_object()).data)

    def post(self, request):
        if hasattr(request.user, "provider_profile"):
            raise ValidationError("Já tens perfil de prestador.")
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def patch(self, request):
        serializer = self.get_serializer(self.get_object(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class IsProvider(permissions.BasePermission):
    message = "Precisas de um perfil de prestador."

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and hasattr(request.user, "provider_profile"))


class MyOfferViewSet(viewsets.ModelViewSet):
    serializer_class = OfferSerializer
    permission_classes = [IsProvider]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Offer.objects.none()
        return Offer.objects.filter(provider=self.request.user.provider_profile)

    def perform_create(self, serializer):
        profile = self.request.user.provider_profile
        category = serializer.validated_data["category"]
        if not profile.covers_category(category):
            raise ValidationError({"category": "Adiciona este serviço ao teu perfil primeiro."})
        serializer.save(provider=profile)


class MyPhotoViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = PortfolioPhotoSerializer
    permission_classes = [IsProvider]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return PortfolioPhoto.objects.none()
        return PortfolioPhoto.objects.filter(provider=self.request.user.provider_profile)

    def perform_create(self, serializer):
        profile = self.request.user.provider_profile
        if profile.photos.count() >= 20:
            raise ValidationError("Máximo de 20 fotos no portefólio.")
        serializer.save(provider=profile)


class ProviderReviewsMixin:
    @action(detail=True, methods=["get"], permission_classes=[permissions.AllowAny])
    def reviews(self, request, pk=None):
        from apps.marketplace.models import Review
        from apps.marketplace.serializers import ReviewSerializer

        provider = get_object_or_404(ProviderProfile, pk=pk)
        qs = Review.objects.filter(target=provider.user).select_related("author__provider_profile")
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(ReviewSerializer(page, many=True).data)


class PublicProviderViewSet(ProviderReviewsMixin, ProviderViewSet):
    lookup_value_regex = r"\d+"


class MyLogoView(APIView):
    """Logótipo da empresa. PUT (multipart, campo `image`) ou DELETE."""

    permission_classes = [IsProvider]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "image_upload"

    def _respond(self, profile):
        return Response(
            MyProviderProfileSerializer(profile, context={"request": self.request}).data
        )

    @extend_schema(
        request={"multipart/form-data": ImageUploadSerializer},
        responses=MyProviderProfileSerializer,
    )
    def put(self, request):
        profile = request.user.provider_profile
        if profile.kind != ProviderProfile.Kind.COMPANY:
            raise ValidationError(
                {"image": "O logótipo é para empresas. Usa a tua foto de perfil."}
            )
        replace_image(
            profile, "logo", process_profile_image(request.FILES.get("image"), mode="logo")
        )
        return self._respond(profile)

    post = put

    @extend_schema(request=None, responses=MyProviderProfileSerializer)
    def delete(self, request):
        profile = request.user.provider_profile
        replace_image(profile, "logo", None)
        return self._respond(profile)
