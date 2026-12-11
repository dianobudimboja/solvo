"""Envio de SMS com backends trocáveis por configuração (``SMS_BACKEND``).

Para produção, cria uma subclasse de ``BaseSMSBackend`` que chame o
fornecedor de SMS escolhido (operadora ou agregador) e aponta o
``SMS_BACKEND`` para ela.
"""

import logging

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


def send_sms(phone: str, message: str) -> None:
    backend = import_string(settings.SMS_BACKEND)()
    backend.send(phone, message)
