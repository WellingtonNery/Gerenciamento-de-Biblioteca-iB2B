"""Comprovantes (DTOs) devolvidos pela fachada de circulação (R4).

A interface web recebe apenas estes objetos imutáveis; nenhuma
coleção ou entidade do domínio atravessa a fronteira.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from biblioteca.dominio.situacao import Situacao


@dataclass(frozen=True)
class ComprovanteReserva:
    id_livro: str
    id_membro: str


@dataclass(frozen=True)
class ComprovanteEmprestimo:
    id_emprestimo: str
    id_livro: str
    id_membro: str
    vencimento: date


@dataclass(frozen=True)
class ComprovanteRenovacao:
    id_livro: str
    novo_vencimento: date
    num_renovacoes: int


@dataclass(frozen=True)
class ComprovanteDevolucao:
    id_livro: str
    id_membro: str
    email_membro: str
    vencimento: date
    devolvido_em: date


@dataclass(frozen=True)
class SituacaoDTO:
    id_livro: str
    situacao: Situacao
    vencimento: date | None
    num_renovacoes: int
