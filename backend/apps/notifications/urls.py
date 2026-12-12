from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import BadgesView, NotificationViewSet

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notifications")

urlpatterns = [path("me/badges/", BadgesView.as_view(), name="badges"), *router.urls]
