"""Configuração da aplicação web.

carregar_env lê um arquivo .env simples (KEY=VALUE, # comenta) e
preenche os valores que ainda não existem no ambiente, sem
dependência externa. O .env não é versionado; .env.example documenta
as chaves.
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
