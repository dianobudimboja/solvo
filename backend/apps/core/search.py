"""Normalização de texto para a pesquisa.

As pessoas escrevem como falam: sem acentos ("reparacao"), pela profissão
em vez do serviço ("canalizador" → "Canalização", "pintor" → "Pintura") ou
com várias palavras ("ac escritorio"). Por isso:

- cada palavra é reduzida a um radical simples (corta as últimas letras),
  o que liga "canalizador"/"canalização", "electricista"/"electricidade";
- a comparação na base de dados é feita com unaccent (extensão do
  PostgreSQL), por isso os acentos não contam;
- todas as palavras têm de aparecer (E), em qualquer campo (OU).

A app usa exactamente a mesma regra para filtrar os serviços localmente
(mobile/src/lib/search.ts), para que os dois lados concordem.
"""

import re
import unicodedata

MIN_STEM = 4


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def stem(word: str) -> str:
    if len(word) < 5:
        return word
    return word[: max(MIN_STEM, len(word) - 3)]


def search_terms(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", strip_accents(text.lower()))
    return [stem(w) for w in words if len(w) >= 2][:6]
