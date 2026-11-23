"""Contratos institucionais do Financeiro (R3 Adapter, papel Target).

GatewayDeCobranca é a porta de SAÍDA (emitir e consultar);
ReceptorDePagamento é a porta de ENTRADA (confirmações vindas dos
bancos). O Financeiro depende só destes contratos; o conhecimento de
cada banco fica no seu adaptador.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from biblioteca.dominio.excecoes import ErroDeDominio


class SituacaoCobranca(Enum):
    ABERTA = "ABERTA"
    QUITADA = "QUITADA"
    DESCONHECIDA = "DESCONHECIDA"


@dataclass(frozen=True)
class SolicitacaoCobranca:
    id_cobranca: str  # identificador interno ("nosso número")
    cpf: str
    valor: Decimal


@dataclass(frozen=True)
class Cobranca:
    id_cobranca: str
    banco: str  # "A" ou "B"
    id_externo: str
    valor: Decimal
    linha_digitavel: str


@dataclass(frozen=True)
class ConfirmacaoPagamento:
    banco: str
    id_externo: str
    id_pagamento: str
    valor_pago: Decimal


class ValorInvalidoException(ErroDeDominio):
    def __init__(self, valor: Decimal) -> None:
        super().__init__(f"valor com mais de duas casas decimais: {valor}")


class GatewayDeCobranca(ABC):
    @abstractmethod
    def emitir_boleto(self, solicitacao: SolicitacaoCobranca) -> Cobranca: ...

    @abstractmethod
    def consultar_situacao(self, cobranca: Cobranca) -> SituacaoCobranca: ...


class ReceptorDePagamento(ABC):
    @abstractmethod
    def confirmar(self, confirmacao: ConfirmacaoPagamento) -> None: ...
