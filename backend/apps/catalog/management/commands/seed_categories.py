from django.core.management.base import BaseCommand

from apps.catalog.seed import seed_categories


class Command(BaseCommand):
    help = "Cria ou actualiza as categorias iniciais do Solvo (idempotente)."

    def handle(self, *args, **options):
        created, updated = seed_categories()
        msg = f"Categorias: {created} criadas, {updated} actualizadas."
        self.stdout.write(self.style.SUCCESS(msg))
