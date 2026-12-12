from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Notification
from .selectors import badge_counts
from .serializers import BadgesSerializer, NotificationSerializer, SeenSerializer


class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        return self.request.user.notifications.all()

    @extend_schema(request=None, responses=NotificationSerializer)
    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        notification = self.get_object()
        services.mark_read(self.get_queryset().filter(pk=notification.pk))
        notification.refresh_from_db()
        return Response(NotificationSerializer(notification).data)

    @extend_schema(request=None, responses={200: None})
    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        return Response({"updated": services.mark_read(self.get_queryset())})


class BadgesView(APIView):
    """Contadores para os separadores e o sino. A app pede de 15 em 15 s."""

    @extend_schema(responses=BadgesSerializer)
    def get(self, request):
        return Response(badge_counts(request.user))

    @extend_schema(request=SeenSerializer, responses=BadgesSerializer)
    def post(self, request):
        """Marca um separador como visto (hoje só "work")."""
        SeenSerializer(data=request.data).is_valid(raise_exception=True)
        provider = getattr(request.user, "provider_profile", None)
        if provider is not None:
            provider.work_seen_at = timezone.now()
            provider.save(update_fields=["work_seen_at"])
        return Response(badge_counts(request.user))
