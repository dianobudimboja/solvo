from django.contrib import admin, messages
from django.contrib.gis.admin import GISModelAdmin
from django.utils.html import format_html

from .models import Offer, PortfolioPhoto, ProviderProfile
from .services import set_verification


class OfferInline(admin.TabularInline):
    model = Offer
    extra = 0


class PhotoInline(admin.TabularInline):
    model = PortfolioPhoto
    extra = 0


@admin.register(ProviderProfile)
class ProviderProfileAdmin(GISModelAdmin):
    list_display = [
        "display_name",
        "kind",
        "user",
        "verification_status",
        "rating_avg",
        "jobs_completed",
        "created_at",
    ]
    list_filter = ["verification_status", "kind", "is_available", "categories__parent"]
    search_fields = ["display_name", "user__phone", "user__name"]
    readonly_fields = [
        "id_document_preview",
        "selfie_preview",
        "rating_avg",
        "rating_count",
        "jobs_completed",
        "verified_at",
    ]
    filter_horizontal = ["categories"]
    inlines = [OfferInline, PhotoInline]
    actions = ["approve", "reject"]

    @admin.display(description="BI")
    def id_document_preview(self, obj):
        if obj.id_document:
            return format_html('<img src="{}" style="max-height:240px">', obj.id_document.url)
        return "—"

    @admin.display(description="Selfie")
    def selfie_preview(self, obj):
        if obj.selfie:
            return format_html('<img src="{}" style="max-height:240px">', obj.selfie.url)
        return "—"

    @admin.action(description="Aprovar verificação")
    def approve(self, request, queryset):
        n = 0
        for profile in queryset.select_related("user"):
            set_verification(profile, ProviderProfile.Verification.VERIFIED)
            n += 1
        self.message_user(request, f"{n} prestador(es) verificado(s).", messages.SUCCESS)

    @admin.action(description="Rejeitar verificação")
    def reject(self, request, queryset):
        n = 0
        for profile in queryset.select_related("user"):
            set_verification(profile, ProviderProfile.Verification.REJECTED)
            n += 1
        self.message_user(request, f"{n} prestador(es) rejeitado(s).", messages.WARNING)
