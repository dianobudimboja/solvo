"""Envio de SMS com backends trocáveis por configuração (``SMS_BACKEND``).

- Desenvolvimento: ``ConsoleSMSBackend`` (o código aparece no log).
- Produção: ``KambaSMSBackend`` (API angolana, Unitel/Movicel/Africell).

O OTP (gerar, guardar só o hash, expirar, limitar tentativas) é nosso
(``OTPCode``); o fornecedor só transporta o SMS. Assim trocar de
fornecedor é mudar ``SMS_BACKEND``, sem tocar no login.
"""

import json
import logging
import urllib.error
import urllib.request
import uuid

from django.conf import settings
from django.utils.module_loading import import_string

logger = logging.getLogger("apps.sms")


class BaseSMSBackend:
    def send(self, phone: str, message: str) -> None:  # pragma: no cover - interface
        raise NotImplementedError


class ConsoleSMSBackend(BaseSMSBackend):
    """Desenvolvimento: escreve o SMS no log em vez de o enviar."""

    def send(self, phone: str, message: str) -> None:
        logger.info("SMS para %s: %s", phone, message)


class LocMemSMSBackend(BaseSMSBackend):
    """Testes: guarda as mensagens em memória."""

    outbox: list[tuple[str, str]] = []

    def send(self, phone: str, message: str) -> None:
        self.outbox.append((phone, message))


class SMSError(Exception):
    """O fornecedor recusou ou não respondeu. A mensagem é segura para mostrar."""


class KambaSMSBackend(BaseSMSBackend):
    """https://kambasms.ao — POST /messages/send com X-API-Key.

    Chaves que começam por ``kamba_test_`` usam o sandbox (não envia nem
    gasta créditos), útil para testar a integração.
    """

    timeout = 10

    def send(self, phone: str, message: str) -> None:
        api_key = settings.KAMBASMS_API_KEY
        if not api_key:
            raise SMSError("Envio de SMS não configurado.")
        body = {"to": phone, "text": message}
        if settings.KAMBASMS_SENDER_ID:
            body["sender_id"] = settings.KAMBASMS_SENDER_ID
        request = urllib.request.Request(
            f"{settings.KAMBASMS_BASE_URL.rstrip('/')}/messages/send",
            data=json.dumps(body).encode(),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-API-Key": api_key,
                # Se a rede falhar a meio e voltarmos a tentar, não envia duas vezes.
                "Idempotency-Key": str(uuid.uuid4()),
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                status = response.status
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode(errors="replace")
            logger.error("KambaSMS recusou o envio (%s): %s", exc.code, detail)
            raise SMSError("Não conseguimos enviar o SMS agora. Tenta dentro de momentos.") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            logger.error("KambaSMS sem resposta: %s", exc)
            raise SMSError("Não conseguimos enviar o SMS agora. Tenta dentro de momentos.") from exc
        # Nunca registar o texto: contém o código.
        logger.info("SMS aceite pela KambaSMS para %s (HTTP %s)", phone[:7] + "…", status)


def send_sms(phone: str, message: str) -> None:
    backend = import_string(settings.SMS_BACKEND)()
    backend.send(phone, message)
