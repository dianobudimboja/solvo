from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from apps.core.phone import InvalidPhone, normalize_phone

from .models import AccountDeletionRequest


class AccountDeletionRequestForm(forms.Form):
    identifier = forms.CharField(
        label="Email ou número de telefone",
        max_length=254,
        strip=True,
        error_messages={"required": "Indica o endereço de email ou número de telefone da conta."},
    )
    reason = forms.CharField(
        label="Motivo do pedido (opcional)",
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    confirm_request = forms.BooleanField(
        label=(
            "Compreendo que a minha identidade terá de ser validada antes de a eliminação "
            "da conta ser executada."
        ),
        error_messages={
            "required": (
                "Confirma que compreendes que a identidade será validada antes da eliminação."
            )
        },
    )

    def clean_identifier(self) -> str:
        raw = (self.cleaned_data.get("identifier") or "").strip()
        if not raw:
            raise ValidationError("Indica o endereço de email ou número de telefone da conta.")

        if "@" in raw:
            email = raw.lower()
            try:
                validate_email(email)
            except ValidationError as exc:
                raise ValidationError(
                    "Indica um endereço de email válido (ex.: nome@exemplo.com)."
                ) from exc
            self.identifier_type = AccountDeletionRequest.IdentifierType.EMAIL
            return email

        try:
            phone = normalize_phone(raw)
        except InvalidPhone as exc:
            raise ValidationError(
                "Indica um email válido ou um número móvel angolano válido (ex.: 923 456 789)."
            ) from exc
        self.identifier_type = AccountDeletionRequest.IdentifierType.PHONE
        return phone
