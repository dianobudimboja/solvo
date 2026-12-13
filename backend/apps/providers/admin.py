from django.contrib import admin, messages
from django.contrib.gis.admin import GISModelAdmin
from django.http import HttpResponseRedirect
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
        "verification_badge",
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
    # Botões "Aprovar"/"Rejeitar" no topo da ficha do prestador.
    change_form_template = "admin/providers/providerprofile/change_form.html"

    @admin.display(description="Verificação", ordering="verification_status")
    def verification_badge(self, obj):
        colors = {"pending": "#B45309", "verified": "#047857", "rejected": "#B91C1C"}
        return format_html(
            '<b style="color:{}">{}</b>',
            colors.get(obj.verification_status, "#334155"),
            obj.get_verification_status_display(),
        )

    def save_model(self, request, obj, form, change):
        """Mudar o estado no formulário tem o mesmo efeito que as acções:
        data de verificação e notificação ao prestador."""
        if change and "verification_status" in form.changed_data:
            new_status = obj.verification_status
            obj.verification_status = form.initial["verification_status"]
            super().save_model(request, obj, form, change)
            set_verification(obj, new_status)
            return
        super().save_model(request, obj, form, change)

    def response_change(self, request, obj):
        for key, status, label, level in (
            ("_approve", ProviderProfile.Verification.VERIFIED, "verificado", messages.SUCCESS),
            ("_reject", ProviderProfile.Verification.REJECTED, "rejeitado", messages.WARNING),
        ):
            if key in request.POST:
                set_verification(obj, status)
                self.message_user(
                    request, f"{obj.display_name}: {label}. O prestador foi notificado.", level
                )
                return HttpResponseRedirect(request.path)
        return super().response_change(request, obj)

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
