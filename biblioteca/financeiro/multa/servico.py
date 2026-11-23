"""Serviços de multa (R2, papel Context) e simulação.

A Multa grava o valor calculado e o id da política aplicada no
momento da emissão: uma troca de política NÃO recalcula multas já
emitidas (não retroatividade). A simulação calcula com todas as
políticas e não cria Multa nem chama o emissor.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from biblioteca.circulacao.eventos.evento import EventoDevolucao
from biblioteca.financeiro.bancos.contratos import (
    Cobranca,
    GatewayDeCobranca,
    SolicitacaoCobranca,
)
from biblioteca.financeiro.multa.selecao import ConfiguracaoAdministrativa, SeletorDePolitica
from biblioteca.financeiro.quitacao import RegistroDeCobrancas


@dataclass(frozen=True)
class Multa:
    id_devolucao: str
    dias_atraso: int
    valor: Decimal
    politica_aplicada: str
    emitida_em: datetime


class ServicoDeMulta:
    def __init__(
        self,
        configuracao: ConfiguracaoAdministrativa,
        gateway: GatewayDeCobranca,
        registro_cobrancas: RegistroDeCobrancas | None = None,
    ) -> None:
        # Qual banco atende a instalação é decidido na montagem: aqui
        # chega só o contrato GatewayDeCobranca (R3), nenhum if por banco.
        self._configuracao = configuracao
        self._gateway = gateway
        self._registro_cobrancas = registro_cobrancas
        self.multas: list[Multa] = []

    def gerar_multa(self, evento: EventoDevolucao) -> Multa | None:
        """Multa só é criada e emitida quando o valor é positivo
        (Figura 2.3, fragmento opt [valor > 0])."""
        dias = evento.dias_atraso()
        politica = self._configuracao.vigente()
        valor = politica.calcular(dias)
        if valor <= 0:
            return None

        multa = Multa(
            id_devolucao=evento.id_devolucao,
            dias_atraso=dias,
            valor=valor,
            politica_aplicada=politica.id(),
            emitida_em=datetime.now(timezone.utc),
        )
        self.multas.append(multa)
        self._emitir(multa, evento)
        return multa

    def _emitir(self, multa: Multa, evento: EventoDevolucao) -> Cobranca:
        solicitacao = SolicitacaoCobranca(
            id_cobranca=str(uuid.uuid4()),
            cpf=evento.id_membro,
            valor=multa.valor,
        )
        cobranca = self._gateway.emitir_boleto(solicitacao)
        if self._registro_cobrancas is not None:
            self._registro_cobrancas.registrar(cobranca)
        return cobranca


class ServicoDeSimulacao:
    def __init__(self, seletor: SeletorDePolitica) -> None:
        self._seletor = seletor

    def simular(self, dias: int) -> dict[str, Decimal]:
        """Calcula com todas as políticas; não cria Multa nem emite."""
        return {p.id(): p.calcular(dias) for p in self._seletor.todas()}
