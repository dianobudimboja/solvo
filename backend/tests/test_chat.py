import pytest
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken

from apps.chat.models import Conversation
from apps.marketplace.models import Proposal

from .test_marketplace import open_request, propose  # noqa: F401 (fixture)


@pytest.fixture
def conversation(as_user, open_request, make_provider):  # noqa: F811
    joana = make_provider("Joana")
    propose(as_user, joana, open_request)
    return Conversation.objects.get(), joana


def test_proposal_opens_conversation_with_system_message(api, conversation):
    conv, joana = conversation
    r = api.get("/api/v1/conversations/")
    assert r.data["count"] == 1
    item = r.data["results"][0]
    assert item["role"] == "client" and item["other"]["name"] == "Joana"
    assert item["last_message"]["kind"] == "system"
    assert joana.user.phone not in str(r.data)


def test_phone_numbers_masked_until_accept(api, as_user, conversation):
    conv, joana = conversation
    joana_api = as_user(joana.user)
    r = joana_api.post(
        f"/api/v1/conversations/{conv.pk}/messages/",
        {"body": "Liga-me: 923 456 789"},
        format="json",
    )
    assert r.status_code == 201
    assert "923" not in r.data["body"]

    api.post(f"/api/v1/proposals/{Proposal.objects.get().pk}/accept/")
    r = joana_api.post(
        f"/api/v1/conversations/{conv.pk}/messages/",
        {"body": "Liga-me: 923 456 789"},
        format="json",
    )
    assert "923 456 789" in r.data["body"]


def test_messages_after_and_unread(api, as_user, conversation):
    conv, joana = conversation
    joana_api = as_user(joana.user)
    first = joana_api.post(
        f"/api/v1/conversations/{conv.pk}/messages/", {"body": "Olá"}, format="json"
    ).data
    joana_api.post(
        f"/api/v1/conversations/{conv.pk}/messages/", {"body": "Tudo bem?"}, format="json"
    )
    assert api.get("/api/v1/conversations/").data["results"][0]["unread"] == 3  # 1 sistema
    msgs = api.get(f"/api/v1/conversations/{conv.pk}/messages/", {"after": first["id"]}).data
    assert [m["body"] for m in msgs] == ["Tudo bem?"]
    api.get(f"/api/v1/conversations/{conv.pk}/messages/")
    assert api.get("/api/v1/conversations/").data["results"][0]["unread"] == 0


def test_outsider_cannot_read_conversation(as_user, make_user, conversation):
    conv, _ = conversation
    outsider = as_user(make_user(name="Curioso"))
    assert outsider.get(f"/api/v1/conversations/{conv.pk}/messages/").status_code == 404


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_websocket_receives_new_messages(conversation):
    from asgiref.sync import sync_to_async

    from apps.chat.services import send_message
    from config.asgi import application

    conv, joana = conversation
    client = await sync_to_async(lambda: conv.client)()
    token = str(AccessToken.for_user(client))

    ws = WebsocketCommunicator(application, f"/ws/chat/{conv.pk}/?token={token}")
    connected, _ = await ws.connect()
    assert connected
    await sync_to_async(send_message)(conversation=conv, sender=joana.user, body="Estou a caminho")
    event = await ws.receive_json_from(timeout=3)
    assert event["body"] == "Estou a caminho" and event["conversation"] == conv.pk
    await ws.disconnect()

    bad = WebsocketCommunicator(application, f"/ws/chat/{conv.pk}/?token=lixo")
    connected, _ = await bad.connect()
    assert not connected
