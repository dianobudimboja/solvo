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
    # Novas áreas (dez. 2026). Extras: outros serviços do mesmo prestador.
    (
        "Ngola Digital",
        "company",
        "websites",
        "Websites institucionais e landing pages",
        250000,
        [
            ("ecommerce", "Loja online com pagamentos", 450000),
            ("seo-anuncios", "Gestão de anúncios Google e Meta", 80000),
        ],
    ),
    (
        "Kianda Apps",
        "company",
        "apps-moveis",
        "Apps Android e iOS (Flutter e React Native)",
        900000,
        [
            ("software-medida", "Sistemas de gestão à medida", 1200000),
            ("integracoes-api", "Integração com Multicaixa e APIs", 300000),
        ],
    ),
    (
        "Edson Dev",
        "individual",
        "software-medida",
        "Backend Python/Django e APIs REST",
        350000,
        [
            ("ia-chatbots", "Chatbots para WhatsApp e site", 200000),
            ("analise-dados", "Dashboards em Power BI", 150000),
        ],
    ),
    (
        "Pixel Mwangolé",
        "individual",
        "design-grafico",
        "Logótipo e identidade visual completa",
        120000,
        [
            ("design-ui-ux", "Design de apps e websites no Figma", 180000),
            ("marketing-digital", "Gestão de redes sociais (mês)", 90000),
        ],
    ),
    (
        "Luz do Sol Energia",
        "company",
        "energia-solar",
        "Kits solares com baterias de lítio",
        1500000,
        [
            ("inversores", "Inversores e UPS para casa e escritório", 250000),
            ("geradores", "Manutenção de geradores", 25000),
        ],
    ),
    (
        "Água Viva Furos",
        "company",
        "furos",
        "Furos de água com licenciamento",
        900000,
        [
            ("bombas-agua", "Bombas e hidropressores", 45000),
            ("cisternas", "Instalação de cisternas", 60000),
        ],
    ),
    (
        "Vigia Segura",
        "company",
        "cctv",
        "Câmaras com visualização no telemóvel",
        180000,
        [
            ("alarmes", "Alarmes com aviso por SMS", 120000),
            ("cerca-electrica", "Cerca eléctrica com certificação", 300000),
        ],
    ),
    (
        "Contas em Dia",
        "company",
        "contabilidade",
        "Contabilidade e IVA para PME",
        75000,
        [
            ("constituicao-empresas", "Constituição de empresa no Guiché Único", 120000),
            ("recursos-humanos", "Processamento salarial e INSS", 40000),
        ],
    ),
    (
        "Cuidar Bem",
        "company",
        "cuidador-idosos",
        "Cuidadores com formação, turnos de 12 h",
        25000,
        [("enfermagem", "Enfermagem ao domicílio", 20000)],
    ),
    (
        "Babás de Confiança",
        "company",
        "babysitter",
        "Babysitters verificadas, à hora ou por mês",
        4000,
    ),
    ("FisioCasa", "individual", "fisioterapia", "Fisioterapia e reabilitação em casa", 15000),
    (
        "PetKianda",
        "company",
        "banho-tosquia",
        "Banho e tosquia ao domicílio",
        12000,
        [("veterinario", "Consulta veterinária ao domicílio", 20000)],
    ),
    ("Lavandaria Express", "company", "lavandaria-entrega", "Recolha e entrega em 48 h", 5000),
    (
        "AutoDiag Luanda",
        "company",
        "diagnostico-auto",
        "Diagnóstico por computador ao domicílio",
        20000,
    ),
    (
        "Brilho Casa",
        "company",
        "limpeza-profunda",
        "Limpeza profunda com equipamento profissional",
        45000,
    ),
    ("Remodela+", "company", "remodelacao", "Remodelação chave na mão de cozinhas e WC", 800000),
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
        for i, (name, kind, slug, title, price, *extra) in enumerate(DEMO):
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
            offers = [(slug, title, price), *(extra[0] if extra else [])]
            categories = {o_slug: Category.objects.get(slug=o_slug) for o_slug, _, _ in offers}
            profile.categories.set(categories.values())
            for o_slug, o_title, o_price in offers:
                Offer.objects.get_or_create(
                    provider=profile,
                    category=categories[o_slug],
                    title=o_title,
                    defaults={"price_from": o_price},
                )
        self.stdout.write(self.style.SUCCESS(f"{len(DEMO)} prestadores de demonstração prontos."))
