from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.core.views import account_deletion_request

admin.site.site_header = "Solvo — administração"
admin.site.site_title = "Solvo"

api_v1 = [
    path("", include("apps.accounts.urls")),
    path("", include("apps.catalog.urls")),
    path("", include("apps.providers.urls")),
    path("", include("apps.marketplace.urls")),
    path("", include("apps.chat.urls")),
    path("", include("apps.moderation.urls")),
    path("", include("apps.notifications.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("health/", include("apps.core.urls")),
    path(
        "privacidade/", TemplateView.as_view(template_name="privacidade.html"), name="privacidade"
    ),
    path("termos/", TemplateView.as_view(template_name="termos.html"), name="termos"),
    path("eliminar-conta/", account_deletion_request, name="eliminar-conta"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
