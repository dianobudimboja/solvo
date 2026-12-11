from django.contrib import admin

from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ["sender", "kind", "body", "created_at", "read_at"]


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ["id", "client", "provider_user", "request", "job", "last_message_at"]
    search_fields = ["client__phone", "provider_user__phone"]
    inlines = [MessageInline]
