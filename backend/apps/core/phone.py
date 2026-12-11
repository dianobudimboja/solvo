"""Números de telefone angolanos.

Aceita "923 456 789", "+244923456789", "00244923456789" e devolve sempre
o formato E.164 "+244923456789". Números móveis angolanos têm 9 dígitos e
começam por 9.
"""

import re

_DIGITS = re.compile(r"\D+")


class InvalidPhone(ValueError):
    pass


def normalize_phone(raw: str) -> str:
    digits = _DIGITS.sub("", raw or "")
    if digits.startswith("00244"):
        digits = digits[5:]
    elif digits.startswith("244") and len(digits) == 12:
        digits = digits[3:]
    if len(digits) != 9 or not digits.startswith("9"):
        raise InvalidPhone("Número inválido. Usa um número móvel angolano, ex.: 923 456 789.")
    return f"+244{digits}"


# Sequências de 9 ou mais dígitos (com espaços, pontos ou hífens pelo meio).
_PHONE_IN_TEXT = re.compile(r"(?:\+?\d[\s.\-]?){9,}")


def mask_phones(text: str) -> str:
    """Esconde números de telefone num texto livre (chat, descrições)."""
    return _PHONE_IN_TEXT.sub("[contacto disponível após o aceite]", text)
