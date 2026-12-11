from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from django.db.models import Count, Exists, OuterRef, Q
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.providers.views import IsProvider

from . import services
from .models import Job, Proposal, ServiceRequest
from .serializers import (
    CancelSerializer,
    DirectHireSerializer,
    JobSerializer,
    NearbyRequestSerializer,
    ProposalSerializer,
    ReviewSerializer,
    ServiceRequestSerializer,
)


class ServiceRequestViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Pedidos publicados pelo cliente."""

    serializer_class = ServiceRequestSerializer
    filterset_fields = ["status"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ServiceRequest.objects.none()
        return (
            ServiceRequest.objects.filter(client=self.request.user)
            .select_related("category", "client")
            .annotate(proposals_count=Count("proposals", filter=~Q(proposals__status="withdrawn")))
        )

    def perform_create(self, serializer):
        serializer.save(client=self.request.user)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        obj = services.cancel_request(client=request.user, request=self.get_object())
        return Response(self.get_serializer(obj).data)

    @extend_schema(responses=ProposalSerializer(many=True))
    @action(detail=True, methods=["get"])
    def proposals(self, request, pk=None):
        obj = self.get_object()
        qs = (
            obj.proposals.exclude(status=Proposal.Status.WITHDRAWN)
            .select_related("provider__user")
            .prefetch_related("provider__categories", "provider__offers")
        )
        return Response(ProposalSerializer(qs, many=True, context={"request": request}).data)


class NearbyRequestViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Feed do prestador: pedidos abertos na sua zona e nos seus serviços."""

    serializer_class = NearbyRequestSerializer
    permission_classes = [IsProvider]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ServiceRequest.objects.none()
        provider = self.request.user.provider_profile
        my_categories = provider.categories.all()
        mine = Proposal.objects.filter(request=OuterRef("pk"), provider=provider)
        return (
            ServiceRequest.objects.filter(status=ServiceRequest.Status.OPEN)
            .exclude(client=self.request.user)
            .filter(Q(category__in=my_categories) | Q(category__parent__in=my_categories))
            .filter(location__dwithin=(provider.location, D(km=provider.radius_km)))
            .annotate(distance=Distance("location", provider.location))
            .annotate(already_proposed=Exists(mine))
            .annotate(proposals_count=Count("proposals"))
            .select_related("category", "client")
            .distinct()
            .order_by("distance", "-created_at")
        )

    @extend_schema(request=ProposalSerializer, responses=ProposalSerializer)
    @action(detail=True, methods=["post"])
    def propose(self, request, pk=None):
        service_request = self.get_object()
        body = ProposalSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        proposal = services.submit_proposal(
            provider=request.user.provider_profile,
            request=service_request,
            price=body.validated_data["price"],
            message=body.validated_data.get("message", ""),
            available_at=body.validated_data.get("available_at"),
        )
        return Response(
            ProposalSerializer(proposal, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class ProposalViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Propostas que enviei (prestador) ou que recebi (cliente)."""

    serializer_class = ProposalSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Proposal.objects.none()
        user = self.request.user
        return (
            Proposal.objects.filter(Q(provider__user=user) | Q(request__client=user))
            .select_related("request", "provider__user")
            .prefetch_related("provider__categories", "provider__offers")
        )

    @extend_schema(request=None, responses=JobSerializer)
    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        job = services.accept_proposal(client=request.user, proposal=self.get_object())
        return Response(
            JobSerializer(job, context={"request": request}).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        obj = services.reject_proposal(client=request.user, proposal=self.get_object())
        return Response(self.get_serializer(obj).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        provider = getattr(request.user, "provider_profile", None)
        if provider is None:
            raise PermissionDenied("Precisas de um perfil de prestador.")
        obj = services.withdraw_proposal(provider=provider, proposal=self.get_object())
        return Response(self.get_serializer(obj).data)


class JobViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Serviços em que participo, como cliente ou como prestador."""

    serializer_class = JobSerializer
    filterset_fields = ["status"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Job.objects.none()
        user = self.request.user
        qs = (
            Job.objects.filter(Q(client=user) | Q(provider__user=user))
            .select_related("client", "provider__user", "category")
            .prefetch_related("reviews", "provider__categories", "provider__offers")
        )
        role = self.request.query_params.get("role")
        if role == "client":
            qs = qs.filter(client=user)
        elif role == "provider":
            qs = qs.filter(provider__user=user)
        return qs

    def _respond(self, job, code=status.HTTP_200_OK):
        job = self.get_queryset().get(pk=job.pk)
        return Response(self.get_serializer(job).data, status=code)

    @extend_schema(request=DirectHireSerializer, responses=JobSerializer)
    def create(self, request):
        """Contratação directa a partir do perfil do prestador."""
        body = DirectHireSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        job = services.direct_hire(client=request.user, **body.validated_data)
        return self._respond(job, status.HTTP_201_CREATED)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        return self._respond(services.accept_job(user=request.user, job=self.get_object()))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        return self._respond(services.decline_job(user=request.user, job=self.get_object()))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._respond(services.start_job(user=request.user, job=self.get_object()))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        return self._respond(services.complete_job(user=request.user, job=self.get_object()))

    @extend_schema(request=CancelSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        body = CancelSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        job = services.cancel_job(
            user=request.user, job=self.get_object(), reason=body.validated_data.get("reason", "")
        )
        return self._respond(job)

    @extend_schema(request=ReviewSerializer, responses=ReviewSerializer)
    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        body = ReviewSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        review = services.leave_review(
            user=request.user,
            job=self.get_object(),
            rating=body.validated_data["rating"],
            comment=body.validated_data.get("comment", ""),
        )
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)
