from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import Conversation
from .services import group_name


class ChatConsumer(AsyncJsonWebsocketConsumer):
    """Só recebe: as mensagens são enviadas pela API REST e difundidas aqui."""

    async def connect(self):
        user = self.scope.get("user")
        self.conversation_id = int(self.scope["url_route"]["kwargs"]["conversation_id"])
        if not user or not user.is_authenticated or not await self._is_participant(user):
            await self.close(code=4403)
            return
        self.group = group_name(self.conversation_id)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def chat_message(self, event):
        await self.send_json(event["message"])

    @database_sync_to_async
    def _is_participant(self, user) -> bool:
        return (
            Conversation.objects.filter(pk=self.conversation_id).filter(client=user).exists()
            or Conversation.objects.filter(pk=self.conversation_id, provider_user=user).exists()
        )
