"""Categorias iniciais do Solvo.

Escolhidas para adesão massiva em Luanda: serviços do dia-a-dia, de
procura recorrente e com muitos prestadores informais. A ordem define a
ordem na app. Ícones: nomes da biblioteca Lucide.
"""

CATEGORIES: list[dict] = [
    {
        "name": "Beleza ao domicílio",
        "slug": "beleza",
        "icon": "sparkles",
        "children": [
            ("Manicure e pedicure", "manicure-pedicure"),
            ("Unhas de gel e acrílico", "unhas-gel"),
            ("Cabeleireiro", "cabeleireiro"),
            ("Tranças e extensões", "trancas"),
            ("Barbeiro", "barbeiro"),
            ("Maquilhagem", "maquilhagem"),
            ("Depilação", "depilacao"),
            ("Pestanas e sobrancelhas", "pestanas-sobrancelhas"),
        ],
    },
    {
        "name": "Reparações domésticas",
        "slug": "reparacoes",
        "icon": "wrench",
        "children": [
            ("Canalização", "canalizacao"),
            ("Electricidade", "electricidade"),
            ("Serralharia", "serralharia"),
            ("Carpintaria", "carpintaria"),
            ("Pequenas reparações", "pequenas-reparacoes"),
            ("Instalação de portões e fechaduras", "fechaduras"),
        ],
    },
    {
        "name": "Ar condicionado",
        "slug": "ar-condicionado",
        "icon": "air-vent",
        "children": [
            ("Instalação de AC", "ac-instalacao"),
            ("Manutenção e limpeza de AC", "ac-manutencao"),
            ("Reparação de AC", "ac-reparacao"),
        ],
    },
    {
        "name": "Limpeza",
        "slug": "limpeza",
        "icon": "spray-can",
        "children": [
            ("Limpeza doméstica", "limpeza-domestica"),
            ("Limpeza pós-obra", "limpeza-pos-obra"),
            ("Limpeza de escritórios", "limpeza-escritorios"),
            ("Limpeza de sofás e tapetes", "limpeza-sofas"),
            ("Limpeza de tanques e cisternas", "limpeza-tanques"),
            ("Desinfestação", "desinfestacao"),
        ],
    },
    {
        "name": "Lavandaria e engomadoria",
        "slug": "lavandaria",
        "icon": "shirt",
        "children": [
            ("Lavar e engomar", "lavar-engomar"),
            ("Engomadoria ao domicílio", "engomadoria"),
            ("Costura e arranjos", "costura"),
        ],
    },
    {
        "name": "Electrodomésticos",
        "slug": "electrodomesticos",
        "icon": "refrigerator",
        "children": [
            ("Frigoríficos e arcas", "frigorificos"),
            ("Máquinas de lavar", "maquinas-lavar"),
            ("Fogões e fornos", "fogoes"),
            ("Televisores", "televisores"),
            ("Geradores", "geradores"),
        ],
    },
    {
        "name": "Tecnologia",
        "slug": "tecnologia",
        "icon": "smartphone",
        "children": [
            ("Reparação de telemóveis", "telemoveis"),
            ("Reparação de computadores", "computadores"),
            ("Instalação de internet e redes", "redes"),
            ("Câmaras de vigilância", "cctv"),
            ("Instalação de DStv e ZAP", "antenas"),
        ],
    },
    {
        "name": "Obras e pintura",
        "slug": "obras",
        "icon": "paint-roller",
        "children": [
            ("Pintura", "pintura"),
            ("Pedreiro", "pedreiro"),
            ("Ladrilhador", "ladrilhador"),
            ("Gesso cartonado e tectos falsos", "gesso"),
            ("Impermeabilização", "impermeabilizacao"),
        ],
    },
    {
        "name": "Mudanças e fretes",
        "slug": "mudancas",
        "icon": "truck",
        "children": [
            ("Mudanças", "mudancas-casa"),
            ("Fretes e transporte de cargas", "fretes"),
            ("Montagem de móveis", "montagem-moveis"),
        ],
    },
    {
        "name": "Explicações e aulas",
        "slug": "aulas",
        "icon": "graduation-cap",
        "children": [
            ("Explicações escolares", "explicacoes"),
            ("Preparação para exames de acesso", "exames-acesso"),
            ("Inglês e outras línguas", "linguas"),
            ("Informática e programação", "aulas-informatica"),
            ("Música", "aulas-musica"),
            ("Condução", "aulas-conducao"),
        ],
    },
    {
        "name": "Cozinha e eventos",
        "slug": "eventos",
        "icon": "chef-hat",
        "children": [
            ("Cozinheira ao domicílio", "cozinheira"),
            ("Catering", "catering"),
            ("Bolos e doces", "bolos"),
            ("Decoração de eventos", "decoracao-eventos"),
            ("Fotografia e vídeo", "fotografia"),
            ("DJ e som", "dj-som"),
        ],
    },
    {
        "name": "Casa e jardim",
        "slug": "casa-jardim",
        "icon": "trees",
        "children": [
            ("Jardinagem", "jardinagem"),
            ("Empregada doméstica", "empregada-domestica"),
            ("Piscinas", "piscinas"),
        ],
    },
    {
        "name": "Auto",
        "slug": "auto",
        "icon": "car",
        "children": [
            ("Mecânico ao domicílio", "mecanico"),
            ("Electricista auto", "electricista-auto"),
            ("Lavagem de carros ao domicílio", "lavagem-auto"),
            ("Bate-chapa e pintura auto", "bate-chapa"),
        ],
    },
    {
        "name": "Bem-estar",
        "slug": "bem-estar",
        "icon": "heart-pulse",
        "children": [
            ("Massagem", "massagem"),
            ("Personal trainer", "personal-trainer"),
            ("Cuidador de idosos", "cuidador-idosos"),
        ],
    },
]


def seed_categories() -> tuple[int, int]:
    """Cria ou actualiza as categorias. Idempotente. Devolve (criadas, actualizadas)."""
    from .models import Category

    created = updated = 0
    for v_order, vertical in enumerate(CATEGORIES):
        parent, was_created = Category.objects.update_or_create(
            slug=vertical["slug"],
            defaults={
                "name": vertical["name"],
                "icon": vertical["icon"],
                "order": v_order,
                "parent": None,
            },
        )
        created += was_created
        updated += not was_created
        for c_order, (name, slug) in enumerate(vertical["children"]):
            _, was_created = Category.objects.update_or_create(
                slug=slug, defaults={"name": name, "parent": parent, "order": c_order}
            )
            created += was_created
            updated += not was_created
    return created, updated
