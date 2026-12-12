import pytest

from .conftest import CACUACO, MORRO_BENTO, TALATONA, VIANA


def search(client, where=TALATONA, **params):
    lat, lng = where
    r = client.get("/api/v1/providers/", {"lat": lat, "lng": lng, **params})
    assert r.status_code == 200, r.data
    return [p["display_name"] for p in r.data["results"]], r.data["results"]


def test_categories_tree_is_public(anon, categories):
    r = anon.get("/api/v1/categories/")
    assert r.status_code == 200
    beleza = next(c for c in r.data if c["slug"] == "beleza")
    assert {"slug": "manicure-pedicure"}.items() <= beleza["children"][0].items()
    from apps.catalog.seed import CATEGORIES

    assert len(r.data) == len(CATEGORIES)
    digital = next(c for c in r.data if c["slug"] == "digital")
    assert len(digital["children"]) >= 10


def test_search_orders_by_distance_and_respects_radius(anon, make_provider):
    make_provider("Perto", where=MORRO_BENTO)
    make_provider("Aqui", where=TALATONA)
    make_provider("Longe", where=VIANA, radius_km=50)  # 21 km: fora do raio da pesquisa
    names, results = search(anon, radius_km=10)
    assert names == ["Aqui", "Perto"]
    assert results[1]["distance_km"] == 4.0 or 3 < results[1]["distance_km"] < 5
    names, _ = search(anon, radius_km=30)
    assert names == ["Aqui", "Perto", "Longe"]


def test_provider_radius_must_reach_the_client(anon, make_provider):
    # O prestador de Cacuaco só trabalha num raio de 10 km: não chega a Talatona.
    make_provider("Cacuaco curto", where=CACUACO, radius_km=10)
    make_provider("Cacuaco longo", where=CACUACO, radius_km=40)
    names, _ = search(anon, radius_km=50)
    assert names == ["Cacuaco longo"]


def test_unverified_providers_are_hidden(anon, make_provider):
    make_provider("Verificada")
    make_provider("Pendente", verified=False)
    names, _ = search(anon)
    assert names == ["Verificada"]


def test_category_matching_service_and_vertical(anon, make_provider):
    make_provider("Manicure", slugs=("manicure-pedicure",))
    make_provider("Beleza toda", slugs=("beleza",))  # vertical cobre todos os serviços
    make_provider("Canalizador", slugs=("canalizacao",))
    names, _ = search(anon, category="manicure-pedicure")
    assert set(names) == {"Manicure", "Beleza toda"}
    names, _ = search(anon, category="beleza")
    assert set(names) == {"Manicure", "Beleza toda"}
    names, _ = search(anon, category="reparacoes")
    assert names == ["Canalizador"]


def test_search_rejects_coordinates_outside_angola(anon, categories):
    r = anon.get("/api/v1/providers/", {"lat": 38.72, "lng": -9.14})  # Lisboa
    assert r.status_code == 400


def test_order_by_rating_and_price_from(anon, make_provider):
    a = make_provider("Boa", where=MORRO_BENTO, price=8000)
    b = make_provider("Óptima", where=MORRO_BENTO, price=12000)
    a.rating_avg, a.rating_count = 4.2, 10
    b.rating_avg, b.rating_count = 4.9, 30
    a.save()
    b.save()
    names, results = search(anon, order="rating")
    assert names == ["Óptima", "Boa"]
    assert float(results[1]["price_from"]) == 8000


def test_public_profile_never_exposes_phone(anon, make_provider):
    p = make_provider("Joana", price=5000)
    r = anon.get(f"/api/v1/providers/{p.pk}/")
    assert r.status_code == 200
    assert p.user.phone not in str(r.data)
    assert r.data["offers"][0]["price_from"] == "5000.00"


def test_become_provider_and_reverification(as_user, make_user, categories):
    user = make_user()
    client = as_user(user)
    body = {
        "display_name": "Kiala Reparações",
        "kind": "company",
        "categories": ["canalizacao", "electricidade"],
        "location": {"lat": TALATONA[0], "lng": TALATONA[1]},
        "radius_km": 15,
    }
    r = client.post("/api/v1/providers/me/", body, format="json")
    assert r.status_code == 201, r.data
    assert r.data["verification_status"] == "pending"
    assert client.post("/api/v1/providers/me/", body, format="json").status_code == 400

    # A equipa verifica; trocar os documentos volta a "pendente".
    profile = user.provider_profile
    profile.verification_status = "verified"
    profile.save()
    from django.core.files.uploadedfile import SimpleUploadedFile

    gif = (
        b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x00\x00"
        b"\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
    )
    r = client.patch(
        "/api/v1/providers/me/",
        {"id_document": SimpleUploadedFile("bi.gif", gif, "image/gif")},
        format="multipart",
    )
    assert r.status_code == 200, r.data
    assert r.data["verification_status"] == "pending"


def test_provider_location_must_be_in_angola(as_user, make_user, categories):
    r = as_user(make_user()).post(
        "/api/v1/providers/me/",
        {
            "display_name": "X",
            "categories": ["canalizacao"],
            "location": {"lat": 13.18, "lng": -8.91},
        },
        format="json",
    )  # lat/lng trocados
    assert r.status_code == 400


def test_offers_only_for_categories_in_profile(as_user, make_provider):
    p = make_provider(slugs=("beleza",))
    client = as_user(p.user)
    ok = client.post(
        "/api/v1/providers/me/offers/",
        {"category": "trancas", "title": "Tranças box", "price_from": "15000"},
        format="json",
    )
    assert ok.status_code == 201, ok.data
    bad = client.post(
        "/api/v1/providers/me/offers/", {"category": "canalizacao", "title": "Canos"}, format="json"
    )
    assert bad.status_code == 400


@pytest.mark.parametrize(
    "q",
    ["canalizador", "canalizacao", "Canalização", "torneira", "kiala", "canal porta"],
)
def test_pesquisa_tolera_acentos_profissao_e_varias_palavras(anon, make_provider, q):
    kiala = make_provider("Kiala Reparações", slugs=("canalizacao",), price=8000)
    kiala.bio = "Reparo torneiras e portas."
    kiala.save()
    make_provider("Joana Nails")  # manicure: nunca deve aparecer

    names, _ = search(anon, q=q)

    assert names == ["Kiala Reparações"]


def test_pesquisa_exige_todas_as_palavras(anon, make_provider):
    make_provider("Kiala Reparações", slugs=("canalizacao",))
    names, _ = search(anon, q="canalizacao manicure")
    assert names == []


def test_mapa_so_mostra_o_ponto_exacto_das_empresas(anon, as_user, make_provider):
    empresa = make_provider("Frio Total", kind="company")
    joana = make_provider("Joana Nails", kind="individual")

    assert anon.get(f"/api/v1/providers/{joana.pk}/").data["map_location"] is None
    loc = anon.get(f"/api/v1/providers/{empresa.pk}/").data["map_location"]
    assert loc == {"lat": pytest.approx(TALATONA[0]), "lng": pytest.approx(TALATONA[1])}

    # A empresa muda o ponto no mapa (ex.: arrastou o marcador para a loja).
    r = as_user(empresa.user).patch(
        "/api/v1/providers/me/", {"location": {"lat": -8.8383, "lng": 13.2344}}, format="json"
    )
    assert r.status_code == 200, r.data
    loc = anon.get(f"/api/v1/providers/{empresa.pk}/").data["map_location"]
    assert loc == {"lat": pytest.approx(-8.8383), "lng": pytest.approx(13.2344)}


def test_comando_verify_provider(anon, make_provider):
    from django.core.management import call_command

    empresa = make_provider("Ngola Digital", kind="company", verified=False)
    assert "Ngola Digital" not in search(anon)[0]  # pendente: invisível

    call_command("verify_provider", empresa.user.phone)

    assert "Ngola Digital" in search(anon)[0]
