"""R3 (Adapter): bancos A e B atrás do mesmo contrato."""

import json
from decimal import Decimal

import pytest

from biblioteca.financeiro.bancos.adaptadores import AdaptadorBancoA, AdaptadorBancoB
from biblioteca.financeiro.bancos.apis import ApiBancoA, ApiBancoB
from biblioteca.financeiro.bancos.contratos import (
    SituacaoCobranca,
    SolicitacaoCobranca,
    ValorInvalidoException,
)
from biblioteca.financeiro.quitacao import RegistroDeCobrancas, ServicoDeQuitacao


def solicitacao_de_7_reais() -> SolicitacaoCobranca:
    return SolicitacaoCobranca(id_cobranca="c1", cpf="12345678900", valor=Decimal("7.00"))


def test_R03_mesma_solicitacao_vira_700_centavos_no_A_e_7_decimal_no_B():
    """Cenário do enunciado (Figura 3.2)."""
    api_a, api_b = ApiBancoA(), ApiBancoB()

    cobranca_a = AdaptadorBancoA(api_a).emitir_boleto(solicitacao_de_7_reais())
    titulo = api_a.titulos[cobranca_a.id_externo]
    assert titulo.centavos == 700 and isinstance(titulo.centavos, int)

    cobranca_b = AdaptadorBancoB(api_b).emitir_boleto(solicitacao_de_7_reais())
    aberta = api_b.cobrancas[cobranca_b.id_externo]
    assert aberta.valor == Decimal("7.00") and isinstance(aberta.valor, Decimal)
    assert aberta.documento == "CPF:12345678900"

    # ambos devolvem o mesmo contrato, com id interno e id externo
    for cobranca in (cobranca_a, cobranca_b):
        assert cobranca.id_cobranca == "c1"
        assert cobranca.valor == Decimal("7.00")


def test_R03_valor_com_mais_de_duas_casas_falha_antes_de_chamar_o_banco():
    api = ApiBancoA()
    ruim = SolicitacaoCobranca(id_cobranca="c1", cpf="1", valor=Decimal("7.001"))
    with pytest.raises(ValorInvalidoException):
        AdaptadorBancoA(api).emitir_boleto(ruim)
    assert api.titulos == {}  # o banco nunca foi chamado


def test_R03_consulta_traduz_o_vocabulario_de_cada_banco():
    api_a, api_b = ApiBancoA(), ApiBancoB()
    adaptador_a, adaptador_b = AdaptadorBancoA(api_a), AdaptadorBancoB(api_b)

    cobranca_a = adaptador_a.emitir_boleto(solicitacao_de_7_reais())
    assert adaptador_a.consultar_situacao(cobranca_a) == SituacaoCobranca.ABERTA
    api_a.titulos[cobranca_a.id_externo].status = "LIQUIDADO"
    assert adaptador_a.consultar_situacao(cobranca_a) == SituacaoCobranca.QUITADA

    cobranca_b = adaptador_b.emitir_boleto(solicitacao_de_7_reais())
    api_b.cobrancas[cobranca_b.id_externo].situacao = "concluida"
    assert adaptador_b.consultar_situacao(cobranca_b) == SituacaoCobranca.QUITADA


def test_R03_notificacao_repetida_nao_gera_segunda_quitacao():
    """Cenário do enunciado (Figura 3.3): o webhook do banco A chega
    duas vezes; quitar_se_aberta devolve False na repetição."""
    api = ApiBancoA()
    registro = RegistroDeCobrancas()
    quitacao = ServicoDeQuitacao(registro)
    adaptador = AdaptadorBancoA(api, receptor=quitacao)

    cobranca = adaptador.emitir_boleto(solicitacao_de_7_reais())
    registro.registrar(cobranca)

    webhook = json.dumps(
        {"nossoNumero": cobranca.id_externo, "idPagamento": "p1", "centavosPagos": 700}
    )
    adaptador.receber_webhook(webhook)
    assert registro.esta_quitada("c1")
    assert registro.quitar_se_aberta("c1", "p2") is False  # já quitada

    adaptador.receber_webhook(webhook)  # reenvio: nada muda, sem erro
    assert registro.esta_quitada("c1")


def test_R03_notificacao_desconhecida_vai_para_conciliacao_manual():
    quitacao = ServicoDeQuitacao(RegistroDeCobrancas())
    AdaptadorBancoB(ApiBancoB(), receptor=quitacao).receber_notificacao(
        {"txid": "inexistente", "idTransacao": "t9", "valorPago": "7.00"}
    )
    assert len(quitacao.nao_conciliadas) == 1
