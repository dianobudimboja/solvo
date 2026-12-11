from django.contrib import admin, messages

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["id", "target", "reason", "reporter", "status", "created_at"]
    list_filter = ["status", "reason"]
    search_fields = ["target__phone", "reporter__phone", "details"]
    actions = ["suspend_target", "mark_reviewed"]

    @admin.action(description="Suspender a conta denunciada")
    def suspend_target(self, request, queryset):
        for report in queryset.select_related("target"):
            report.target.is_active = False
            report.target.save(update_fields=["is_active"])
        n = queryset.update(status=Report.Status.ACTIONED)
        self.message_user(request, f"{n} denúncia(s) resolvidas com suspensão.", messages.WARNING)

    @admin.action(description="Marcar como revista")
    def mark_reviewed(self, request, queryset):
        queryset.update(status=Report.Status.REVIEWED)
