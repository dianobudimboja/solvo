"""Dados de demonstração: prestadores verificados em Talatona e Morro Bento.

Só para desenvolvimento. Não usar em produção.
"""

import random

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Category
from apps.catalog.seed import seed_categories
from apps.core.geo import make_point
from apps.providers.models import Offer, ProviderProfile

DEMO = [
    ("Joana Nails", "individual", "manicure-pedicure", "Manicure e pedicure com gel", 8000),
    ("Studio Kianda", "company", "cabeleireiro", "Cortes, tranças e penteados", 12000),
    ("Tranças da Bela", "individual", "trancas", "Box braids e nagô", 15000),
    ("Barbearia Mwangolé", "company", "barbeiro", "Corte e barba ao domicílio", 5000),
    ("Kiala Canalizações", "individual", "canalizacao", "Fugas, torneiras e esquentadores", 10000),
    ("Electro Talatona", "company", "electricidade", "Instalações e quadros eléctricos", 15000),
    ("Frio Total", "company", "ac-manutencao", "Limpeza e carga de gás de AC", 18000),
    ("Limpa Bem", "company", "limpeza-domestica", "Limpeza doméstica completa", 20000),
    ("Engomadoria da Tia Rosa", "individual", "engomadoria", "Engomar ao domicílio", 6000),
    ("TecFix", "individual", "telemoveis", "Ecrãs, baterias e software", 7000),
    ("Pinturas Ngola", "company", "pintura", "Pintura interior e exterior", 25000),
    ("Mudanças Rápidas", "company", "mudancas-casa", "Mudanças com carrinha e equipa", 40000),
    ("Prof. Mateus", "individual", "explicacoes", "Matemática e Física, 10.ª–12.ª", 5000),
    ("Sabores da Banda", "individual", "cozinheira", "Cozinha angolana para eventos", 30000),
    ("Mecânico Zé", "individual", "mecanico", "Diagnóstico e reparação ao domicílio", 15000),
]
ZONES = [
    ("Talatona", -8.9167, 13.1833),
    ("Morro Bento", -8.8916, 13.2083),
    ("Benfica", -8.9500, 13.1500),
    ("Camama", -8.9330, 13.2400),
]


class Command(BaseCommand):
    help = "Cria prestadores de demonstração (apenas DEBUG)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo só corre com DEBUG=True.")
        seed_categories()
        rng = random.Random(42)
        for i, (name, kind, slug, title, price) in enumerate(DEMO):
            zone, lat, lng = ZONES[i % len(ZONES)]
            user, _ = User.objects.get_or_create(phone=f"+24499900{i:04d}", defaults={"name": name})
            profile, _ = ProviderProfile.objects.update_or_create(
                user=user,
                defaults={
                    "display_name": name,
                    "kind": kind,
                    "address_text": f"{zone}, Luanda",
                    "location": make_point(
                        lat + rng.uniform(-0.01, 0.01), lng + rng.uniform(-0.01, 0.01)
                    ),
                    "radius_km": 15,
                    "verification_status": "verified",
                    "verified_at": timezone.now(),
                    "rating_avg": round(rng.uniform(4.1, 5.0), 2),
                    "rating_count": rng.randint(3, 60),
                    "jobs_completed": rng.randint(5, 120),
                    "bio": f"{title}. Atendemos em {zone} e arredores.",
                },
            )
            category = Category.objects.get(slug=slug)
            profile.categories.set([category])
            Offer.objects.get_or_create(
                provider=profile, category=category, title=title, defaults={"price_from": price}
            )
        self.stdout.write(self.style.SUCCESS(f"{len(DEMO)} prestadores de demonstração prontos."))
