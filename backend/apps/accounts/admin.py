from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-created_at"]
    list_display = ["phone", "email", "name", "is_active", "created_at"]
    list_filter = ["is_active", "is_staff", "is_phone_verified"]
    search_fields = ["phone", "email", "name"]
    fieldsets = [
        (None, {"fields": ["phone", "email", "password"]}),
        (
            "Perfil",
            {
                "fields": [
                    "name",
                    "avatar",
                    "contact_phone",
                    "is_phone_verified",
                    "is_email_verified",
                ]  # fmt: skip
            },
        ),
        ("Permissões", {"fields": ["is_active", "is_staff", "is_superuser", "groups"]}),
    ]
    add_fieldsets = [(None, {"classes": ["wide"], "fields": ["phone", "password1", "password2"]})]
