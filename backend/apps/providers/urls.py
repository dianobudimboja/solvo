from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    MyLogoView,
    MyOfferViewSet,
    MyPhotoViewSet,
    MyProviderProfileView,
    PublicProviderViewSet,
)

router = DefaultRouter()
router.register("providers/me/offers", MyOfferViewSet, basename="my-offers")
router.register("providers/me/photos", MyPhotoViewSet, basename="my-photos")
router.register("providers", PublicProviderViewSet, basename="providers")

urlpatterns = [
    path("providers/me/", MyProviderProfileView.as_view(), name="my-provider-profile"),
    path("providers/me/logo/", MyLogoView.as_view(), name="my-logo"),
    *router.urls,
]
