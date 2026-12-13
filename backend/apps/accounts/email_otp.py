"""Envio do código por email, com backends trocáveis (``OTP_EMAIL_BACKEND``).

- Desenvolvimento: ``ConsoleEmailBackend`` (o código aparece no log).
- Produção: ``BrevoEmailBackend`` (API HTTPS; plano gratuito = 300/dia).

Não usamos SMTP: o plano gratuito do Render bloqueia as portas 25/465/587.
O OTP em si (gerar, hash, expirar, tentativas) é o mesmo do SMS (``OTPCode``).
"""

import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.utils.module_loading import import_string

logger = logging.getLogger("apps.email")


class EmailError(Exception):
    """O fornecedor recusou ou não respondeu. A mensagem é segura para mostrar."""


class BaseEmailBackend:
    def send(self, email: str, subject: str, text: str) -> None:  # pragma: no cover
        raise NotImplementedError


class ConsoleEmailBackend(BaseEmailBackend):
    def send(self, email: str, subject: str, text: str) -> None:
        logger.info("Email para %s [%s]: %s", email, subject, text)


class LocMemEmailBackend(BaseEmailBackend):
    outbox: list[tuple[str, str, str]] = []

    def send(self, email: str, subject: str, text: str) -> None:
        self.outbox.append((email, subject, text))


class BrevoEmailBackend(BaseEmailBackend):
    """https://developers.brevo.com — POST /v3/smtp/email com o cabeçalho api-key."""

    timeout = 10
    url = "https://api.brevo.com/v3/smtp/email"

    def send(self, email: str, subject: str, text: str) -> None:
        if not settings.BREVO_API_KEY or not settings.BREVO_SENDER_EMAIL:
            raise EmailError("Envio de email não configurado.")
        body = {
            "sender": {"name": settings.BREVO_SENDER_NAME, "email": settings.BREVO_SENDER_EMAIL},
            "to": [{"email": email}],
            "subject": subject,
            "textContent": text,
        }
        request = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode(),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "api-key": settings.BREVO_API_KEY,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                status = response.status
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode(errors="replace")
            logger.error("Brevo recusou o envio (%s): %s", exc.code, detail)
            raise EmailError(
                "Não conseguimos enviar o email agora. Tenta dentro de momentos."
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            logger.error("Brevo sem resposta: %s", exc)
            raise EmailError(
                "Não conseguimos enviar o email agora. Tenta dentro de momentos."
            ) from exc
        # Nunca registar o texto: contém o código.
        logger.info("Email aceite pela Brevo para %s (HTTP %s)", email.split("@")[-1], status)


def send_email_code(email: str, code: str) -> None:
    backend = import_string(settings.OTP_EMAIL_BACKEND)()
    minutes = settings.OTP_TTL_SECONDS // 60
    backend.send(
        email,
        f"{code} é o teu código do Solvo",
        f"O teu código do Solvo é {code}.\n\nExpira em {minutes} minutos. "
        "Se não foste tu a pedi-lo, ignora este email.",
    )
