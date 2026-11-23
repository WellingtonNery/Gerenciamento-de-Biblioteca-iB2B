"""Adaptadores dos bancos A e B (R3, papel Adapter, de objeto).

Convertem nos DOIS sentidos: na saída, SolicitacaoCobranca vira a
chamada própria de cada API; na entrada, a notificação de pagamento
de cada banco vira ConfirmacaoPagamento entregue ao
ReceptorDePagamento. Toda conversão de valor, documento, situação e
identificador mora aqui; o Financeiro não tem um if por banco.
"""

from __future__ import annotations

import json
from decimal import Decimal

from biblioteca.financeiro.bancos.apis import ApiBancoA, ApiBancoB
from biblioteca.financeiro.bancos.contratos import (
    Cobranca,
    ConfirmacaoPagamento,
    GatewayDeCobranca,
    ReceptorDePagamento,
    SituacaoCobranca,
    SolicitacaoCobranca,
    ValorInvalidoException,
)


class AdaptadorBancoA(GatewayDeCobranca):
    def __init__(self, api: ApiBancoA, receptor: ReceptorDePagamento | None = None) -> None:
        self._api = api
        self._receptor = receptor

    # saída

    def emitir_boleto(self, solicitacao: SolicitacaoCobranca) -> Cobranca:
        centavos = self._para_centavos(solicitacao.valor)
        titulo = self._api.gerar_titulo(solicitacao.cpf, centavos)
        return Cobranca(
            id_cobranca=solicitacao.id_cobranca,
            banco="A",
            id_externo=titulo.nosso_numero,
            valor=solicitacao.valor,
            linha_digitavel=f"BCA.{titulo.nosso_numero}.{centavos:08d}",
        )

    def consultar_situacao(self, cobranca: Cobranca) -> SituacaoCobranca:
        return self._traduzir(self._api.consultar_titulo(cobranca.id_externo))

    # entrada (webhook JSON do banco A)

    def receber_webhook(self, json_bruto: str) -> None:
        dados = json.loads(json_bruto)
        confirmacao = ConfirmacaoPagamento(
            banco="A",
            id_externo=dados["nossoNumero"],
            id_pagamento=dados["idPagamento"],
            valor_pago=Decimal(dados["centavosPagos"]).scaleb(-2),
        )
        assert self._receptor is not None, "adaptador A sem receptor configurado"
        self._receptor.confirmar(confirmacao)

    # conversões privadas

    @staticmethod
    def _para_centavos(valor: Decimal) -> int:
        centavos = valor.scaleb(2)  # equivale ao movePointRight(2)
        if centavos != centavos.to_integral_value():
            raise ValorInvalidoException(valor)  # antes de chamar o banco
        return int(centavos)

    @staticmethod
    def _traduzir(status_a: str) -> SituacaoCobranca:
        return {
            "EM_ABERTO": SituacaoCobranca.ABERTA,
            "LIQUIDADO": SituacaoCobranca.QUITADA,
        }.get(status_a, SituacaoCobranca.DESCONHECIDA)


class AdaptadorBancoB(GatewayDeCobranca):
    def __init__(self, api: ApiBancoB, receptor: ReceptorDePagamento | None = None) -> None:
        self._api = api
        self._receptor = receptor

    # saída

    def emitir_boleto(self, solicitacao: SolicitacaoCobranca) -> Cobranca:
        if solicitacao.valor != solicitacao.valor.quantize(Decimal("0.01")):
            raise ValorInvalidoException(solicitacao.valor)
        documento = self._para_documento(solicitacao.cpf)
        cobranca_b = self._api.abrir_cobranca(documento, solicitacao.valor)
        return Cobranca(
            id_cobranca=solicitacao.id_cobranca,
            banco="B",
            id_externo=cobranca_b.txid,
            valor=solicitacao.valor,
            linha_digitavel=f"BCB/{cobranca_b.txid}/{solicitacao.valor}",
        )

    def consultar_situacao(self, cobranca: Cobranca) -> SituacaoCobranca:
        return self._traduzir(self._api.status_cobranca(cobranca.id_externo))

    # entrada (notificação do banco B, já desserializada)

    def receber_notificacao(self, dados: dict) -> None:
        confirmacao = ConfirmacaoPagamento(
            banco="B",
            id_externo=dados["txid"],
            id_pagamento=dados["idTransacao"],
            valor_pago=Decimal(dados["valorPago"]),
        )
        assert self._receptor is not None, "adaptador B sem receptor configurado"
        self._receptor.confirmar(confirmacao)

    # conversões privadas

    @staticmethod
    def _para_documento(cpf: str) -> str:
        return f"CPF:{cpf}"

    @staticmethod
    def _traduzir(status_b: str) -> SituacaoCobranca:
        return {
            "ativa": SituacaoCobranca.ABERTA,
            "concluida": SituacaoCobranca.QUITADA,
        }.get(status_b, SituacaoCobranca.DESCONHECIDA)
