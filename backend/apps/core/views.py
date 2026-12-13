from datetime import timedelta

from django.db import connection, transaction
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .forms import AccountDeletionRequestForm
from .models import AccountDeletionRequest


@extend_schema(exclude=True)
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response({"status": "ok"})


@require_http_methods(["GET", "POST"])
def account_deletion_request(request):
    """Página pública para solicitar a eliminação de uma conta Solvo."""
    submitted = False
    submitted_identifier = ""

    if request.method == "POST":
        form = AccountDeletionRequestForm(request.POST)
        if form.is_valid():
            identifier_type = form.identifier_type
            identifier = form.cleaned_data["identifier"]
            reason = (form.cleaned_data.get("reason") or "").strip()

            # Evita duplicação de pedidos abertos ou recentes sem revelar se já
            # existia algum pedido ou se existe conta associada.
            cutoff = timezone.now() - timedelta(hours=24)
            open_statuses = [
                AccountDeletionRequest.Status.PENDING_VERIFICATION,
                AccountDeletionRequest.Status.IDENTITY_VERIFIED,
            ]
            with transaction.atomic():
                already_open = AccountDeletionRequest.objects.filter(
                    identifier_type=identifier_type,
                    identifier=identifier,
                    status__in=open_statuses,
                ).exists()
                recently_submitted = AccountDeletionRequest.objects.filter(
                    identifier_type=identifier_type,
                    identifier=identifier,
                    created_at__gte=cutoff,
                ).exists()
                if not already_open and not recently_submitted:
                    AccountDeletionRequest.objects.create(
                        identifier_type=identifier_type,
                        identifier=identifier,
                        reason=reason,
                    )

            submitted = True
            submitted_identifier = identifier
            form = AccountDeletionRequestForm()
    else:
        form = AccountDeletionRequestForm()

    return render(
        request,
        "eliminar_conta.html",
        {
            "form": form,
            "submitted": submitted,
            "submitted_identifier": submitted_identifier,
        },
    )
