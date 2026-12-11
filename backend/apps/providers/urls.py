from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import MyOfferViewSet, MyPhotoViewSet, MyProviderProfileView, PublicProviderViewSet

router = DefaultRouter()
router.register("providers/me/offers", MyOfferViewSet, basename="my-offers")
router.register("providers/me/photos", MyPhotoViewSet, basename="my-photos")
router.register("providers", PublicProviderViewSet, basename="providers")

urlpatterns = [
    path("providers/me/", MyProviderProfileView.as_view(), name="my-provider-profile"),
    *router.urls,
]
