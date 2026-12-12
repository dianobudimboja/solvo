"""Notificações e contadores: o utilizador sabe sempre que algo precisa dele."""

from django.core.management import call_command

from apps.marketplace.models import Proposal
from apps.notifications.models import Notification

from .test_marketplace import open_request, propose  # noqa: F401  (fixture + helper)


def badges(client):
    r = client.get("/api/v1/me/badges/")
    assert r.status_code == 200, r.data
    return r.data


def kinds(user):
    return list(Notification.objects.filter(user=user).values_list("kind", flat=True))


def test_percurso_completo_avisa_cada_lado(api, as_user, client_user, open_request, make_provider):  # noqa: F811
    joana = make_provider("Joana")
    joana_api = as_user(joana.user)

    # Pedido novo na zona: conta no "Trabalho" da Joana.
    assert badges(joana_api)["work"] == 1
    # Ao abrir o separador, deixa de contar como novo.
    assert joana_api.post("/api/v1/me/badges/", {"tab": "work"}, format="json").data["work"] == 0

    propose(as_user, joana, open_request, "9000")
    b = badges(api)
    assert b["requests"] == 1  # proposta à espera de resposta
    assert b["notifications"] == 1
    assert b["messages"] == 1  # mensagem de sistema "Nova proposta" na conversa
    n = api.get("/api/v1/notifications/").data["results"][0]
    assert n["kind"] == "proposal_received" and n["link"] == f"/request/{open_request.pk}"
    assert "9 000 Kz" in n["body"] and n["is_read"] is False

    job_id = api.post(f"/api/v1/proposals/{Proposal.objects.get().pk}/accept/").data["id"]
    assert badges(api)["requests"] == 0  # já respondeu
    assert kinds(joana.user) == ["proposal_accepted"]
    assert badges(joana_api)["notifications"] == 1

    joana_api.post(f"/api/v1/jobs/{job_id}/start/")
    joana_api.post(f"/api/v1/jobs/{job_id}/complete/")
    assert kinds(client_user)[:2] == ["job_completed", "job_started"]  # mais recente primeiro

    api.post(f"/api/v1/jobs/{job_id}/review/", {"rating": 5}, format="json")
    assert kinds(joana.user)[0] == "review_received"


def test_contratacao_directa_e_cancelamento(api, as_user, client_user, make_provider):
    joana = make_provider("Joana", price=7000)
    joana_api = as_user(joana.user)
    joana_api.post("/api/v1/me/badges/", {"tab": "work"}, format="json")

    job_id = api.post(
        "/api/v1/jobs/",
        {"provider": joana.pk, "category": "manicure-pedicure", "offer": joana.offers.get().pk},
        format="json",
    ).data["id"]
    assert badges(joana_api)["work"] == 1  # serviço para aceitar
    assert kinds(joana.user) == ["job_requested"]

    api.post(f"/api/v1/jobs/{job_id}/cancel/")
    assert badges(joana_api)["work"] == 0
    assert kinds(joana.user)[0] == "job_cancelled"
    assert kinds(client_user) == []  # quem cancela não é avisado de si próprio


def test_marcar_como_lidas(api, as_user, open_request, make_provider):  # noqa: F811
    for name in ("Joana", "Maria"):
        propose(as_user, make_provider(name), open_request)
    assert badges(api)["notifications"] == 2

    first = api.get("/api/v1/notifications/").data["results"][0]["id"]
    assert api.post(f"/api/v1/notifications/{first}/read/").data["is_read"] is True
    assert badges(api)["notifications"] == 1

    assert api.post("/api/v1/notifications/read-all/").data["updated"] == 1
    assert badges(api)["notifications"] == 0


def test_cada_um_so_ve_as_suas(api, as_user, make_user, open_request, make_provider):  # noqa: F811
    propose(as_user, make_provider("Joana"), open_request)
    other = as_user(make_user(name="Outro"))
    assert other.get("/api/v1/notifications/").data["count"] == 0
    mine = api.get("/api/v1/notifications/").data["results"][0]["id"]
    assert other.post(f"/api/v1/notifications/{mine}/read/").status_code == 404


def test_verificacao_avisa_o_prestador(make_provider):
    empresa = make_provider("Ngola Digital", kind="company", verified=False)
    call_command("verify_provider", empresa.user.phone)
    n = Notification.objects.get(user=empresa.user)
    assert n.kind == "provider_verified" and n.link == "/work"
    # Aprovar de novo não duplica o aviso.
    call_command("verify_provider", empresa.user.phone)
    assert Notification.objects.filter(user=empresa.user).count() == 1


def test_prestador_por_verificar_nao_tem_contador_de_trabalho(as_user, open_request, make_provider):  # noqa: F811
    pending = make_provider("Pendente", verified=False)
    assert badges(as_user(pending.user))["work"] == 0
