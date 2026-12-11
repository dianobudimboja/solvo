from rest_framework.routers import DefaultRouter

from .views import JobViewSet, NearbyRequestViewSet, ProposalViewSet, ServiceRequestViewSet

router = DefaultRouter()
router.register("requests/nearby", NearbyRequestViewSet, basename="nearby-requests")
router.register("requests", ServiceRequestViewSet, basename="requests")
router.register("proposals", ProposalViewSet, basename="proposals")
router.register("jobs", JobViewSet, basename="jobs")
urlpatterns = router.urls
