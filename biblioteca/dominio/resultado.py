"""Resultado padrão das operações do sistema.

Toda operação de caso de uso devolve um Resultado em vez de deixar
exceções cruas atravessarem a fachada (regra 2 do planejamento).

codigo classifica a recusa para a fronteira (a web traduz em HTTP):
REGRA (regra de negócio), NAO_ENCONTRADO (registro inexistente) e
ERRO_INTERNO (falha técnica, sem detalhes). Sucesso usa OK.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from biblioteca.dominio.excecoes import ErroDeDominio, RecursoNaoEncontradoException

OK = "OK"
REGRA = "REGRA"
NAO_ENCONTRADO = "NAO_ENCONTRADO"
ERRO_INTERNO = "ERRO_INTERNO"


@dataclass(frozen=True)
class Resultado:
    """Saída uniforme de qualquer caso de uso: sucesso ou recusa com motivo."""

    sucesso: bool
    mensagem: str
    dados: dict[str, Any] = field(default_factory=dict)
    codigo: str = OK

    @classmethod
    def ok(cls, mensagem: str, **dados: Any) -> "Resultado":
        """Operação concluída. Os dados extras vão no dicionário."""
        return cls(sucesso=True, mensagem=mensagem, dados=dados, codigo=OK)

    @classmethod
    def recusado(cls, mensagem: str, **dados: Any) -> "Resultado":
        """Regra de negócio recusou a operação (não é erro de programa)."""
        return cls(sucesso=False, mensagem=mensagem, dados=dados, codigo=REGRA)

    @classmethod
    def da_recusa(cls, erro: ErroDeDominio, **dados: Any) -> "Resultado":
        """Converte uma exceção de domínio, classificando pelo TIPO."""
        codigo = NAO_ENCONTRADO if isinstance(erro, RecursoNaoEncontradoException) else REGRA
        return cls(sucesso=False, mensagem=str(erro), dados=dados, codigo=codigo)

    @classmethod
    def erro_interno(cls, mensagem: str, **dados: Any) -> "Resultado":
        """Falha técnica (banco fora do ar etc.), sem detalhes internos."""
        return cls(sucesso=False, mensagem=mensagem, dados=dados, codigo=ERRO_INTERNO)
