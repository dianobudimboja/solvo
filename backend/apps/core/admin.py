from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from apps.accounts.models import User

from .models import AccountDeletionRequest


@admin.register(AccountDeletionRequest)
class AccountDeletionRequestAdmin(admin.ModelAdmin):
    list_display = [
        "reference_code",
        "identifier_type",
        "identifier",
        "status",
        "matched_account",
        "verified_at",
        "created_at",
    ]
    list_filter = ["status", "identifier_type", "created_at"]
    search_fields = ["reference_code", "identifier", "reason"]
    readonly_fields = [
        "reference_code",
        "identifier_type",
        "identifier",
        "reason",
        "matched_account",
        "verified_at",
        "processed_at",
        "created_at",
        "updated_at",
    ]
    actions = ["mark_identity_verified", "mark_completed", "mark_rejected"]

    @admin.display(description="Conta Solvo associada")
    def matched_account(self, obj: AccountDeletionRequest) -> str:
        if obj.identifier_type == AccountDeletionRequest.IdentifierType.EMAIL:
            user = User.objects.filter(email=obj.identifier).first()
        else:
            user = User.objects.filter(phone=obj.identifier).first()
        if user is None:
            return "Sem conta correspondente"
        return f"#{user.pk} ({user})"

    @admin.action(description="Marcar identidade como validada")
    def mark_identity_verified(self, request, queryset):
        updated = 0
        for item in queryset.filter(status=AccountDeletionRequest.Status.PENDING_VERIFICATION):
            item.mark_identity_verified()
            updated += 1
        self.message_user(
            request,
            f"{updated} pedido(s) marcados com identidade validada.",
            messages.INFO,
        )

    @admin.action(description="Marcar eliminação como concluída (exige identidade validada)")
    def mark_completed(self, request, queryset):
        completed = 0
        skipped = 0
        for item in queryset.all():
            try:
                item.mark_completed()
                completed += 1
            except ValidationError:
                skipped += 1
        if completed:
            self.message_user(
                request,
                f"{completed} pedido(s) concluídos.",
                messages.SUCCESS,
            )
        if skipped:
            self.message_user(
                request,
                f"{skipped} pedido(s) ignorados por não terem a identidade validada.",
                messages.WARNING,
            )

    @admin.action(description="Rejeitar pedido(s)")
    def mark_rejected(self, request, queryset):
        rejected = 0
        for item in queryset.exclude(status=AccountDeletionRequest.Status.COMPLETED):
            item.mark_rejected()
            rejected += 1
        self.message_user(request, f"{rejected} pedido(s) rejeitados.", messages.WARNING)
