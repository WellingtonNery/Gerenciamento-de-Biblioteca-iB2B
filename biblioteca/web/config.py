"""Configuração da aplicação web.

carregar_env lê um arquivo .env simples (KEY=VALUE, # comenta) e
preenche os valores que ainda não existem no ambiente, sem
dependência externa. O .env não é versionado; .env.example documenta
as chaves.

As funções ler_* validam cada valor na partida: configuração inválida
interrompe a aplicação em vez de cair em silêncio num padrão.
"""

from __future__ import annotations

import os
from pathlib import Path


def carregar_env(caminho: str = ".env") -> None:
    arquivo = Path(caminho)
    if not arquivo.is_file():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, _, valor = linha.partition("=")
        os.environ.setdefault(chave.strip(), valor.strip())


class ConfiguracaoInvalidaException(Exception):
    """Valor de configuração inválido: a aplicação não sobe (fail fast),
    do mesmo jeito que acontece com um PERFIL desconhecido."""


def ler_escolha(chave: str, opcoes: set[str], padrao: str) -> str:
    valor = os.environ.get(chave, padrao).strip().upper()
    if valor not in opcoes:
        raise ConfiguracaoInvalidaException(
            f"{chave}={valor!r} inválido; use um de {sorted(opcoes)}"
        )
    return valor


def ler_numero(chave: str, padrao: float) -> float:
    bruto = os.environ.get(chave, str(padrao))
    try:
        return float(bruto)
    except ValueError as erro:
        raise ConfiguracaoInvalidaException(f"{chave}={bruto!r} não é um número") from erro


def ler_ligado(chave: str, padrao: bool = True) -> bool:
    return os.environ.get(chave, "1" if padrao else "0").strip() != "0"
