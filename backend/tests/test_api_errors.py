import pytest
from django.urls import path

from apps.core import middleware  # noqa: F401


def boom(request):
    raise RuntimeError("falha simulada")


urlpatterns = [path("api/v1/boom/", boom)]


@pytest.mark.django_db
def test_api_404_e_json(client):
    r = client.get("/api/v1/nao-existe/")
    assert r.status_code == 404
    assert r.json()["detail"]


@pytest.mark.urls("tests.test_api_errors")
def test_api_500_e_json(client):
    client.raise_request_exception = False
    r = client.get("/api/v1/boom/")
    assert r.status_code == 500
    assert "problema" in r.json()["detail"]
