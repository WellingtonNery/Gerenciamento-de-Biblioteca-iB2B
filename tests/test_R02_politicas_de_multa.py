"""R2 (Strategy): políticas de cálculo de multa."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from biblioteca.circulacao.eventos.evento import EventoDevolucao
from biblioteca.financeiro.bancos.adaptadores import AdaptadorBancoA
from biblioteca.financeiro.bancos.apis import ApiBancoA
from biblioteca.financeiro.multa.selecao import (
    ConfiguracaoAdministrativa,
    PoliticaInexistenteException,
    SeletorDePolitica,
)
from biblioteca.financeiro.multa.servico import ServicoDeMulta, ServicoDeSimulacao


def evento_com_atraso(dias: int) -> EventoDevolucao:
    return EventoDevolucao(
        id_devolucao="d1",
        id_livro="l1",
        id_membro="12345678900",
        vencimento=date(2026, 11, 10),
        devolvido_em=date(2026, 11, 10) + timedelta(days=dias),
    )


def test_R02_cenario_do_enunciado_para_5_dias_e_0_dias():
    """Página 10: d=5 -> ORIGINAL 5,00; TOLERANCIA 3,00; TETO 5,00.
    d=0 -> todas 0,00."""
    simulacao = ServicoDeSimulacao(SeletorDePolitica())

    com_5 = simulacao.simular(5)
    assert com_5 == {
        "ORIGINAL": Decimal("5.00"),
        "TETO": Decimal("5.00"),
        "TOLERANCIA": Decimal("3.00"),
    }

    com_0 = simulacao.simular(0)
    assert set(com_0.values()) == {Decimal("0.00")}


def test_R02_teto_limita_em_20():
    simulacao = ServicoDeSimulacao(SeletorDePolitica())
    com_25 = simulacao.simular(25)
    assert com_25["ORIGINAL"] == Decimal("25.00")
    assert com_25["TETO"] == Decimal("20.00")
    assert com_25["TOLERANCIA"] == Decimal("23.00")


def test_R02_devolucao_antes_do_vencimento_vale_zero():
    """Defesa max(0, ...): dias negativos não geram multa negativa."""
    simulacao = ServicoDeSimulacao(SeletorDePolitica())
    assert set(simulacao.simular(-3).values()) == {Decimal("0.00")}


def test_R02_simulacao_nao_cria_multa_nem_emite():
    api = ApiBancoA()
    seletor = SeletorDePolitica()
    servico = ServicoDeMulta(
        ConfiguracaoAdministrativa(seletor), AdaptadorBancoA(api)
    )
    ServicoDeSimulacao(seletor).simular(5)
    assert servico.multas == []
    assert api.titulos == {}


def test_R02_multa_grava_valor_e_politica_e_nao_e_retroativa():
    seletor = SeletorDePolitica()
    configuracao = ConfiguracaoAdministrativa(seletor)
    servico = ServicoDeMulta(configuracao, AdaptadorBancoA(ApiBancoA()))

    multa = servico.gerar_multa(evento_com_atraso(5))
    assert multa.valor == Decimal("5.00")
    assert multa.politica_aplicada == "ORIGINAL"

    configuracao.definir_politica("TOLERANCIA")  # troca administrativa
    assert multa.valor == Decimal("5.00")  # multa emitida não recalcula
    nova = servico.gerar_multa(evento_com_atraso(5))
    assert nova.valor == Decimal("3.00")
    assert nova.politica_aplicada == "TOLERANCIA"


def test_R02_multa_zero_nao_e_criada_nem_emitida():
    api = ApiBancoA()
    servico = ServicoDeMulta(
        ConfiguracaoAdministrativa(SeletorDePolitica()), AdaptadorBancoA(api)
    )
    assert servico.gerar_multa(evento_com_atraso(0)) is None
    assert servico.multas == []
    assert api.titulos == {}


def test_R02_politica_inexistente_recusada_ao_salvar():
    configuracao = ConfiguracaoAdministrativa(SeletorDePolitica())
    with pytest.raises(PoliticaInexistenteException):
        configuracao.definir_politica("DOBRO")
    assert configuracao.politica_vigente == "ORIGINAL"  # nada mudou
