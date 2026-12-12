"""Aprova (ou rejeita) a verificação de um prestador pelo número de telefone.

Equivale à acção "Aprovar verificação" do admin, para quando não há
interface à mão (testes no telemóvel, suporte):

    python manage.py verify_provider 923456789
    python manage.py verify_provider 923456789 --reject
    python manage.py verify_provider --list        # pendentes
"""

from django.core.management.base import BaseCommand, CommandError

from apps.core.phone import InvalidPhone, normalize_phone
from apps.providers.models import ProviderProfile
from apps.providers.services import set_verification


class Command(BaseCommand):
    help = "Aprova ou rejeita a verificação de um prestador (pelo telefone)."

    def add_arguments(self, parser):
        parser.add_argument("phone", nargs="?")
        parser.add_argument("--reject", action="store_true", help="Rejeitar em vez de aprovar.")
        parser.add_argument("--list", action="store_true", help="Listar prestadores pendentes.")

    def handle(self, *args, phone=None, reject=False, list=False, **options):
        if list or not phone:
            pending = ProviderProfile.objects.filter(
                verification_status=ProviderProfile.Verification.PENDING
            ).select_related("user")
            for p in pending:
                docs = "BI+selfie" if p.id_document and p.selfie else "sem documentos"
                self.stdout.write(
                    f"{p.user.phone}  {p.display_name}  ({p.get_kind_display()}, {docs})"
                )
            if not pending:
                self.stdout.write("Nenhum prestador pendente.")
            return

        try:
            number = normalize_phone(phone)
        except InvalidPhone as exc:
            raise CommandError(str(exc)) from exc
        profile = ProviderProfile.objects.filter(user__phone=number).first()
        if profile is None:
            raise CommandError(f"{number} não tem perfil de prestador.")

        if reject:
            set_verification(profile, ProviderProfile.Verification.REJECTED)
            self.stdout.write(self.style.WARNING(f"{profile.display_name}: verificação rejeitada."))
        else:
            set_verification(profile, ProviderProfile.Verification.VERIFIED)
            self.stdout.write(
                self.style.SUCCESS(f"{profile.display_name}: verificado. Já aparece nas pesquisas.")
            )
