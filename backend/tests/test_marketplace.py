import pytest

from apps.marketplace.models import Job, Proposal, ServiceRequest

from .conftest import TALATONA, VIANA


@pytest.fixture
def open_request(api, categories):
    r = api.post(
        "/api/v1/requests/",
        {
            "category": "manicure-pedicure",
            "title": "Manicure hoje",
            "description": "Gel nas mãos, em casa, depois das 17h.",
            "location": {"lat": TALATONA[0], "lng": TALATONA[1]},
            "address_text": "Talatona",
            "budget": "10000",
        },
        format="json",
    )
    assert r.status_code == 201, r.data
    return ServiceRequest.objects.get(pk=r.data["id"])


def propose(as_user, provider, request, price="9000"):
    return as_user(provider.user).post(
        f"/api/v1/requests/nearby/{request.pk}/propose/",
        {"price": price, "message": "Posso às 18h."},
        format="json",
    )


def test_request_needs_a_concrete_service(api, categories):
    r = api.post(
        "/api/v1/requests/",
        {
            "category": "beleza",
            "title": "x",
            "description": "y",
            "location": {"lat": TALATONA[0], "lng": TALATONA[1]},
        },
        format="json",
    )
    assert r.status_code == 400


def test_nearby_feed_matches_area_and_services(as_user, open_request, make_provider):
    near = make_provider("Perto")
    vertical = make_provider("Beleza toda", slugs=("beleza",))
    far = make_provider("Viana", where=VIANA, radius_km=10)
    plumber = make_provider("Canalizador", slugs=("canalizacao",))

    def feed(p):
        r = as_user(p.user).get("/api/v1/requests/nearby/")
        assert r.status_code == 200
        return [x["id"] for x in r.data["results"]]

    assert feed(near) == [open_request.pk]
    assert feed(vertical) == [open_request.pk]
    assert feed(far) == [] and feed(plumber) == []
    # O feed não revela a localização exacta do cliente.
    item = as_user(near.user).get("/api/v1/requests/nearby/").data["results"][0]
    assert "location" not in item and item["distance_km"] is not None


def test_feed_requires_provider_profile(api, open_request):
    assert api.get("/api/v1/requests/nearby/").status_code == 403


def test_full_flow_propose_accept_complete_review(
    api, as_user, client_user, open_request, make_provider
):
    joana = make_provider("Joana")
    maria = make_provider("Maria")
    assert propose(as_user, joana, open_request, "9000").status_code == 201
    assert propose(as_user, maria, open_request, "8500").status_code == 201
    assert propose(as_user, joana, open_request).status_code == 400  # só uma por pedido

    r = api.get(f"/api/v1/requests/{open_request.pk}/proposals/")
    assert [p["provider"]["display_name"] for p in r.data] == ["Maria", "Joana"]  # mais barata
    joana_proposal = Proposal.objects.get(provider=joana)

    r = api.post(f"/api/v1/proposals/{joana_proposal.pk}/accept/")
    assert r.status_code == 201, r.data
    job_id = r.data["id"]
    assert r.data["status"] == "accepted"
    assert r.data["contact"]["phone"] == joana.user.phone  # contacto desbloqueado
    assert Proposal.objects.get(provider=maria).status == "not_selected"
    open_request.refresh_from_db()
    assert open_request.status == "assigned"

    joana_api = as_user(joana.user)
    job = joana_api.get(f"/api/v1/jobs/{job_id}/").data
    assert job["my_role"] == "provider" and job["contact"]["phone"] == client_user.phone
    assert job["actions"] == ["start", "cancel"]

    assert api.post(f"/api/v1/jobs/{job_id}/start/").status_code == 403  # só o prestador
    assert joana_api.post(f"/api/v1/jobs/{job_id}/complete/").status_code == 400  # salto
    assert joana_api.post(f"/api/v1/jobs/{job_id}/start/").data["status"] == "in_progress"
    assert api.post(f"/api/v1/jobs/{job_id}/cancel/").status_code == 400  # já começou
    assert joana_api.post(f"/api/v1/jobs/{job_id}/complete/").data["status"] == "completed"

    r = api.post(
        f"/api/v1/jobs/{job_id}/review/", {"rating": 5, "comment": "Impecável."}, format="json"
    )
    assert r.status_code == 201
    assert (
        api.post(f"/api/v1/jobs/{job_id}/review/", {"rating": 1}, format="json").status_code == 400
    )  # uma por lado
    assert (
        joana_api.post(f"/api/v1/jobs/{job_id}/review/", {"rating": 4}, format="json").status_code
        == 201
    )

    joana.refresh_from_db()
    assert (float(joana.rating_avg), joana.rating_count, joana.jobs_completed) == (5.0, 1, 1)
    reviews = api.get(f"/api/v1/providers/{joana.pk}/reviews/").data["results"]
    assert reviews[0]["comment"] == "Impecável."


def test_only_request_owner_accepts(as_user, make_user, open_request, make_provider):
    joana = make_provider("Joana")
    propose(as_user, joana, open_request)
    proposal = Proposal.objects.get()
    intruder = as_user(make_user(name="Intruso"))
    # Nem sequer a vê: não é dele.
    assert intruder.post(f"/api/v1/proposals/{proposal.pk}/accept/").status_code == 404


def test_unverified_provider_cannot_propose(as_user, open_request, make_provider):
    pending = make_provider("Pendente", verified=False)
    assert propose(as_user, pending, open_request).status_code == 403


def test_cannot_propose_outside_radius_even_by_id(as_user, open_request, make_provider):
    far = make_provider("Viana", where=VIANA, radius_km=10)
    r = propose(as_user, far, open_request)
    assert r.status_code == 404  # fora do feed = não existe para ele


def test_provider_cancel_reopens_request(api, as_user, open_request, make_provider):
    joana, maria = make_provider("Joana"), make_provider("Maria")
    propose(as_user, joana, open_request)
    propose(as_user, maria, open_request)
    job_id = api.post(f"/api/v1/proposals/{Proposal.objects.get(provider=joana).pk}/accept/").data[
        "id"
    ]

    r = as_user(joana.user).post(
        f"/api/v1/jobs/{job_id}/cancel/", {"reason": "Imprevisto"}, format="json"
    )
    assert r.data["status"] == "cancelled"
    open_request.refresh_from_db()
    assert open_request.status == "open"
    assert Proposal.objects.get(provider=maria).status == "pending"
    assert Proposal.objects.get(provider=joana).status == "withdrawn"
    # O cliente pode aceitar a Maria a seguir.
    r = api.post(f"/api/v1/proposals/{Proposal.objects.get(provider=maria).pk}/accept/")
    assert r.status_code == 201, r.data


def test_client_cancel_closes_request(api, as_user, open_request, make_provider):
    joana = make_provider("Joana")
    propose(as_user, joana, open_request)
    job_id = api.post(f"/api/v1/proposals/{Proposal.objects.get().pk}/accept/").data["id"]
    assert api.post(f"/api/v1/jobs/{job_id}/cancel/").data["status"] == "cancelled"
    open_request.refresh_from_db()
    assert open_request.status == "cancelled"


def test_direct_hire_flow(api, as_user, make_provider, client_user):
    joana = make_provider("Joana", price=7000)
    offer = joana.offers.get()
    r = api.post(
        "/api/v1/jobs/",
        {
            "provider": joana.pk,
            "category": "manicure-pedicure",
            "offer": offer.pk,
            "description": "Pés e mãos",
        },
        format="json",
    )
    assert r.status_code == 201, r.data
    assert r.data["status"] == "requested" and r.data["contact"] is None
    assert r.data["price"] == "7000.00"
    job_id = r.data["id"]

    joana_api = as_user(joana.user)
    assert joana_api.get(f"/api/v1/jobs/{job_id}/").data["actions"] == [
        "accept",
        "decline",
        "cancel",
    ]
    r = joana_api.post(f"/api/v1/jobs/{job_id}/accept/")
    assert r.data["status"] == "accepted" and r.data["contact"]["phone"] == client_user.phone

    assert api.get("/api/v1/jobs/", {"role": "client"}).data["count"] == 1
    assert api.get("/api/v1/jobs/", {"role": "provider"}).data["count"] == 0


def test_direct_hire_rules(api, as_user, make_provider):
    joana = make_provider("Joana")
    other = make_provider("Outra", price=100)
    bad_cat = api.post(
        "/api/v1/jobs/", {"provider": joana.pk, "category": "canalizacao"}, format="json"
    )
    assert bad_cat.status_code == 400
    wrong_offer = api.post(
        "/api/v1/jobs/",
        {"provider": joana.pk, "category": "manicure-pedicure", "offer": other.offers.get().pk},
        format="json",
    )
    assert wrong_offer.status_code == 400
    self_hire = as_user(joana.user).post(
        "/api/v1/jobs/", {"provider": joana.pk, "category": "manicure-pedicure"}, format="json"
    )
    assert self_hire.status_code == 400


def test_decline_and_review_requires_completion(api, as_user, make_provider):
    joana = make_provider("Joana")
    job_id = api.post(
        "/api/v1/jobs/", {"provider": joana.pk, "category": "manicure-pedicure"}, format="json"
    ).data["id"]
    assert (
        api.post(f"/api/v1/jobs/{job_id}/review/", {"rating": 5}, format="json").status_code == 400
    )
    assert as_user(joana.user).post(f"/api/v1/jobs/{job_id}/decline/").data["status"] == "declined"
    assert Job.objects.get(pk=job_id).status == "declined"


def test_cancel_open_request(api, as_user, open_request, make_provider):
    propose(as_user, make_provider("Joana"), open_request)
    r = api.post(f"/api/v1/requests/{open_request.pk}/cancel/")
    assert r.data["status"] == "cancelled"
    assert Proposal.objects.get().status == "not_selected"


def test_reports(api, make_user):
    target = make_user(name="Burlão")
    r = api.post(
        "/api/v1/reports/",
        {"target": target.pk, "reason": "fraud", "details": "Pediu pagamento adiantado."},
        format="json",
    )
    assert r.status_code == 201
    assert api.get("/api/v1/reports/").data["count"] == 1
