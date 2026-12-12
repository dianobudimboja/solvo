"""Categorias iniciais do Solvo.

Escolhidas para adesão massiva em Luanda: serviços do dia-a-dia, de
procura recorrente e com muitos prestadores informais. A ordem define a
ordem na app. Ícones: nomes da biblioteca Lucide.

Os slugs são estáveis: nunca mudar um slug existente (há prestadores e
pedidos ligados). Para retirar um serviço, deixar de o listar aqui não
o apaga; fazê-lo numa migração de dados.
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
            ("Penteados para noivas e eventos", "penteados-eventos"),
            ("Depilação", "depilacao"),
            ("Pestanas e sobrancelhas", "pestanas-sobrancelhas"),
            ("Estética facial", "estetica-facial"),
        ],
    },
    {
        "name": "Reparações domésticas",
        "slug": "reparacoes",
        "icon": "wrench",
        "children": [
            ("Canalização", "canalizacao"),
            ("Desentupimentos", "desentupimentos"),
            ("Electricidade", "electricidade"),
            ("Esquentadores e cilindros", "esquentadores"),
            ("Serralharia", "serralharia"),
            ("Carpintaria", "carpintaria"),
            ("Vidraceiro", "vidraceiro"),
            ("Instalação de portões e fechaduras", "fechaduras"),
            ("Pequenas reparações", "pequenas-reparacoes"),
        ],
    },
    {
        "name": "Limpeza",
        "slug": "limpeza",
        "icon": "spray-can",
        "children": [
            ("Limpeza doméstica", "limpeza-domestica"),
            ("Limpeza profunda", "limpeza-profunda"),
            ("Limpeza pós-obra", "limpeza-pos-obra"),
            ("Limpeza de escritórios", "limpeza-escritorios"),
            ("Limpeza de sofás e tapetes", "limpeza-sofas"),
            ("Limpeza de colchões", "limpeza-colchoes"),
            ("Limpeza de vidros e fachadas", "limpeza-vidros"),
            ("Limpeza de tanques e cisternas", "limpeza-tanques"),
            ("Desinfestação", "desinfestacao"),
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
            ("Carga de gás", "ac-gas"),
            ("AC para escritórios e lojas", "ac-comercial"),
            ("Câmaras frigoríficas", "camaras-frigorificas"),
        ],
    },
    {
        "name": "Energia e água",
        "slug": "agua-energia",
        "icon": "zap",
        "children": [
            ("Energia solar: painéis e baterias", "energia-solar"),
            ("Geradores: instalação e manutenção", "geradores"),
            ("Inversores e UPS", "inversores"),
            ("Quadros eléctricos e estabilizadores", "estabilizadores"),
            ("Bombas de água e hidropressores", "bombas-agua"),
            ("Instalação de cisternas e tanques", "cisternas"),
            ("Furos de água", "furos"),
            ("Tratamento e filtros de água", "filtros-agua"),
        ],
    },
    {
        "name": "Electrodomésticos",
        "slug": "electrodomesticos",
        "icon": "refrigerator",
        "children": [
            ("Frigoríficos e arcas", "frigorificos"),
            ("Máquinas de lavar roupa", "maquinas-lavar"),
            ("Máquinas de lavar loiça", "maquinas-loica"),
            ("Fogões e fornos", "fogoes"),
            ("Micro-ondas e pequenos aparelhos", "pequenos-aparelhos"),
            ("Televisores", "televisores"),
            ("Instalação de electrodomésticos", "instalacao-electrodomesticos"),
        ],
    },
    {
        "name": "Tecnologia e assistência",
        "slug": "tecnologia",
        "icon": "smartphone",
        "children": [
            ("Reparação de telemóveis", "telemoveis"),
            ("Reparação de computadores", "computadores"),
            ("Impressoras", "impressoras"),
            ("Recuperação de dados", "recuperacao-dados"),
            ("Instalação de internet e redes", "redes"),
            ("Suporte informático para empresas", "suporte-ti"),
            ("Instalação de DStv e ZAP", "antenas"),
            ("Configuração de casa inteligente", "casa-inteligente"),
        ],
    },
    {
        "name": "Software e digital",
        "slug": "digital",
        "icon": "code",
        "children": [
            ("Desenvolvimento de websites", "websites"),
            ("Lojas online (e-commerce)", "ecommerce"),
            ("Aplicações móveis (Android e iOS)", "apps-moveis"),
            ("Software à medida e sistemas de gestão", "software-medida"),
            ("Integrações, APIs e automação", "integracoes-api"),
            ("Inteligência artificial e chatbots", "ia-chatbots"),
            ("Design UI/UX", "design-ui-ux"),
            ("Design gráfico e identidade visual", "design-grafico"),
            ("Marketing digital e redes sociais", "marketing-digital"),
            ("SEO e anúncios Google/Meta", "seo-anuncios"),
            ("Domínios, alojamento e e-mail profissional", "alojamento-email"),
            ("Cibersegurança", "ciberseguranca"),
            ("Análise de dados e Power BI", "analise-dados"),
            ("Edição de vídeo e motion design", "edicao-video"),
        ],
    },
    {
        "name": "Segurança",
        "slug": "seguranca",
        "icon": "shield-check",
        "children": [
            ("Câmaras de vigilância (CCTV)", "cctv"),
            ("Alarmes e sensores", "alarmes"),
            ("Cerca eléctrica", "cerca-electrica"),
            ("Vídeo-porteiro e controlo de acessos", "controlo-acessos"),
            ("Fechaduras inteligentes", "fechaduras-inteligentes"),
            ("Seguranças e vigilantes", "vigilantes"),
        ],
    },
    {
        "name": "Obras e remodelações",
        "slug": "obras",
        "icon": "paint-roller",
        "children": [
            ("Pintura", "pintura"),
            ("Pedreiro", "pedreiro"),
            ("Ladrilhador", "ladrilhador"),
            ("Gesso cartonado e tectos falsos", "gesso"),
            ("Pavimentos e flutuante", "pavimentos"),
            ("Remodelação de cozinhas e casas de banho", "remodelacao"),
            ("Alumínios e caixilharia", "aluminios"),
            ("Telhados e coberturas", "telhados"),
            ("Impermeabilização", "impermeabilizacao"),
            ("Arquitectura e projectos", "arquitectura"),
        ],
    },
    {
        "name": "Casa e jardim",
        "slug": "casa-jardim",
        "icon": "trees",
        "children": [
            ("Jardinagem", "jardinagem"),
            ("Paisagismo", "paisagismo"),
            ("Piscinas", "piscinas"),
            ("Cortinados e estores", "cortinados"),
            ("Decoração de interiores", "decoracao-interiores"),
            ("Montagem de móveis", "montagem-moveis"),
        ],
    },
    {
        "name": "Família e cuidados",
        "slug": "familia",
        "icon": "hand-heart",
        "children": [
            ("Empregada doméstica", "empregada-domestica"),
            ("Babysitter", "babysitter"),
            ("Cuidador de idosos", "cuidador-idosos"),
            ("Enfermagem ao domicílio", "enfermagem"),
            ("Motorista particular", "motorista"),
            ("Cozinheira diária", "cozinheira-diaria"),
        ],
    },
    {
        "name": "Lavandaria e engomadoria",
        "slug": "lavandaria",
        "icon": "shirt",
        "children": [
            ("Lavar e engomar", "lavar-engomar"),
            ("Engomadoria ao domicílio", "engomadoria"),
            ("Recolha e entrega de roupa", "lavandaria-entrega"),
            ("Cortinados, edredões e tapetes", "lavagem-texteis"),
            ("Lavagem de calçado", "lavagem-calcado"),
            ("Costura e arranjos", "costura"),
        ],
    },
    {
        "name": "Mudanças e entregas",
        "slug": "mudancas",
        "icon": "truck",
        "children": [
            ("Mudanças", "mudancas-casa"),
            ("Fretes e transporte de cargas", "fretes"),
            ("Estafeta e entregas", "estafeta"),
            ("Embalagem e desmontagem", "embalagem"),
            ("Recolha de entulho e monos", "entulho"),
        ],
    },
    {
        "name": "Explicações e aulas",
        "slug": "aulas",
        "icon": "graduation-cap",
        "children": [
            ("Explicações escolares", "explicacoes"),
            ("Preparação para exames de acesso", "exames-acesso"),
            ("Explicações universitárias", "explicacoes-universitarias"),
            ("Inglês e outras línguas", "linguas"),
            ("Programação e robótica para crianças", "programacao-criancas"),
            ("Informática e programação", "aulas-informatica"),
            ("Música", "aulas-musica"),
            ("Condução", "aulas-conducao"),
        ],
    },
    {
        "name": "Eventos e catering",
        "slug": "eventos",
        "icon": "chef-hat",
        "children": [
            ("Cozinheira ao domicílio", "cozinheira"),
            ("Catering", "catering"),
            ("Bolos e doces", "bolos"),
            ("Decoração de eventos", "decoracao-eventos"),
            ("Fotografia e vídeo", "fotografia"),
            ("DJ e som", "dj-som"),
            ("Aluguer de mesas, cadeiras e tendas", "aluguer-eventos"),
            ("Animação infantil", "animacao-infantil"),
            ("Mestre de cerimónias", "mestre-cerimonias"),
            ("Empregados de mesa e bartenders", "servico-mesa"),
        ],
    },
    {
        "name": "Auto",
        "slug": "auto",
        "icon": "car",
        "children": [
            ("Mecânico ao domicílio", "mecanico"),
            ("Diagnóstico electrónico", "diagnostico-auto"),
            ("Electricista auto", "electricista-auto"),
            ("Pneus e alinhamento", "pneus"),
            ("Lavagem de carros ao domicílio", "lavagem-auto"),
            ("Bate-chapa e pintura auto", "bate-chapa"),
            ("Reboque", "reboque"),
            ("Som, alarme e GPS auto", "som-auto"),
        ],
    },
    {
        "name": "Bem-estar e saúde",
        "slug": "bem-estar",
        "icon": "heart-pulse",
        "children": [
            ("Massagem", "massagem"),
            ("Fisioterapia ao domicílio", "fisioterapia"),
            ("Personal trainer", "personal-trainer"),
            ("Yoga e pilates", "yoga-pilates"),
            ("Nutricionista", "nutricionista"),
        ],
    },
    {
        "name": "Negócios e profissionais",
        "slug": "negocios",
        "icon": "briefcase",
        "children": [
            ("Contabilidade e fiscalidade", "contabilidade"),
            ("Constituição de empresas", "constituicao-empresas"),
            ("Apoio jurídico", "juridico"),
            ("Tradução e legalização de documentos", "traducao"),
            ("Consultoria de gestão", "consultoria"),
            ("Recursos humanos e salários", "recursos-humanos"),
            ("Gráfica e impressão", "grafica"),
            ("Assistente virtual e secretariado", "assistente-virtual"),
        ],
    },
    {
        "name": "Animais de estimação",
        "slug": "animais",
        "icon": "paw-print",
        "children": [
            ("Banho e tosquia", "banho-tosquia"),
            ("Veterinário ao domicílio", "veterinario"),
            ("Passeio de cães", "passeio-caes"),
            ("Hotel e cuidador de animais", "hotel-animais"),
            ("Treino canino", "treino-canino"),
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
