from django.db import transaction
from django.utils import timezone

from apps.notifications import services as notifications

from .models import ProviderProfile


@transaction.atomic
def set_verification(profile: ProviderProfile, status: str) -> ProviderProfile:
    """Aprovar/rejeitar a verificação (admin e comando) e avisar o prestador."""
    if profile.verification_status == status:
        return profile
    profile.verification_status = status
    fields = ["verification_status"]
    if status == ProviderProfile.Verification.VERIFIED:
        profile.verified_at = timezone.now()
        fields.append("verified_at")
    profile.save(update_fields=fields)
    notifications.provider_verification(profile)
    return profile
