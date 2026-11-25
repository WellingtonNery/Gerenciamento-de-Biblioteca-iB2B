"""R4 (Facade): entrada única, operações atômicas, recusa vira Resultado."""

from datetime import date, timedelta

import pytest

from biblioteca.circulacao.fachada import ServicoDeCirculacao
from biblioteca.circulacao.solicitacoes.executor import ExecutorDeSolicitacoes
from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoesEmMemoria
from biblioteca.circulacao.tratadores.devolucao import TratadorDeDevolucao
from biblioteca.circulacao.tratadores.emprestimo import TratadorDeEmprestimo
from biblioteca.dominio.modelos import PRAZO_EMPRESTIMO_DIAS, Livro, Membro
from biblioteca.persistencia.familia_memoria import FabricaEmMemoria


@pytest.fixture
def ambiente():
    """Composition root dos testes: família em memória (R8) com um
    livro e um membro já cadastrados."""
    fabrica = FabricaEmMemoria()
    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_livros(uow).salvar(
        Livro(id="l1", titulo="Dom Casmurro", autor="Machado de Assis")
    )
    fabrica.criar_repositorio_membros(uow).salvar(
        Membro(id="m1", nome="Ana", email="ana@biblioteca.example")
    )
    uow.confirmar()

    circulacao = ServicoDeCirculacao(fabrica)
    executor = ExecutorDeSolicitacoes(RegistroDeSolicitacoesEmMemoria())
    return {
        "fabrica": fabrica,
        "emprestimo": TratadorDeEmprestimo(circulacao, executor),
        "devolucao": TratadorDeDevolucao(circulacao),
    }


def test_R04_fluxo_completo_de_circulacao(ambiente):
    emprestimo = ambiente["emprestimo"]
    devolucao = ambiente["devolucao"]

    assert emprestimo.reservar("l1", "m1").sucesso
    assert emprestimo.consultar("l1").dados["situacao"] == "RESERVADO"

    efetivacao = emprestimo.efetivar_emprestimo("l1", "m1")
    assert efetivacao.sucesso
    vencimento = (date.today() + timedelta(days=PRAZO_EMPRESTIMO_DIAS)).isoformat()
    assert efetivacao.dados["vencimento"] == vencimento

    assert emprestimo.renovar("l1").sucesso
    assert emprestimo.consultar("l1").dados["num_renovacoes"] == 1

    retorno = devolucao.registrar_devolucao("l1")
    assert retorno.sucesso
    assert emprestimo.consultar("l1").dados["situacao"] == "DEVOLVIDO"

    assert devolucao.registrar_inspecao("l1", "aprovado").sucesso
    consulta = emprestimo.consultar("l1")
    assert consulta.dados["situacao"] == "LIVRE"
    assert consulta.dados["num_renovacoes"] == 0


def test_R04_recusa_de_regra_vira_resultado_sem_excecao(ambiente):
    emprestimo = ambiente["emprestimo"]
    devolucao = ambiente["devolucao"]
    emprestimo.reservar("l1", "m1")
    emprestimo.efetivar_emprestimo("l1", "m1")
    devolucao.registrar_devolucao("l1")

    # Figura 1.4: reservar livro devolvido e ainda não inspecionado
    retorno = emprestimo.reservar("l1", "m1")
    assert not retorno.sucesso
    assert "inválida" in retorno.mensagem


def test_R04_membro_inexistente_nada_e_gravado(ambiente):
    emprestimo = ambiente["emprestimo"]
    fabrica = ambiente["fabrica"]

    retorno = emprestimo.reservar("l1", "fantasma")
    assert not retorno.sucesso

    uow = fabrica.criar_unidade_de_trabalho()
    livro = fabrica.criar_repositorio_livros(uow).buscar("l1")
    assert livro.situacao().name == "LIVRE"  # desfazer() restaurou tudo
    assert livro.reservante is None


def test_R04_emprestimo_grava_livro_e_movimentacao_juntos(ambiente):
    emprestimo = ambiente["emprestimo"]
    fabrica = ambiente["fabrica"]
    emprestimo.reservar("l1", "m1")
    emprestimo.efetivar_emprestimo("l1", "m1")

    uow = fabrica.criar_unidade_de_trabalho()
    movimentos = fabrica.criar_repositorio_movimentacao(uow).listar_por_livro("l1")
    assert len(movimentos) == 1
    assert movimentos[0].id_membro == "m1"


def test_R04_web_nao_precisa_conhecer_colecoes(ambiente):
    """O tratador devolve apenas Resultado com dados primitivos:
    nenhuma entidade ou coleção atravessa a fronteira."""
    retorno = ambiente["emprestimo"].consultar("l1")
    assert set(retorno.dados) == {"id_livro", "situacao", "vencimento", "num_renovacoes"}
    assert all(
        valor is None or isinstance(valor, (str, int)) for valor in retorno.dados.values()
    )


def test_R04_efetivacao_valida_e_remove_a_reserva_ativa(ambiente):
    """Cenário do enunciado: a efetivação valida a reserva, REMOVE a
    reserva ativa, cria o empréstimo e atualiza o Livro, sem expor
    coleções (a interface recebe só o comprovante no Resultado)."""
    emprestimo = ambiente["emprestimo"]
    fabrica = ambiente["fabrica"]
    emprestimo.reservar("l1", "m1")

    resultado = emprestimo.efetivar_emprestimo("l1", "m1")
    assert resultado.sucesso
    assert set(resultado.dados) == {"id_emprestimo", "id_livro", "id_membro", "vencimento"}

    uow = fabrica.criar_unidade_de_trabalho()
    livro = fabrica.criar_repositorio_livros(uow).buscar("l1")
    assert livro.reservante is None  # reserva ativa removida
    assert livro.tomador.id == "m1"  # quem está com o livro
    assert len(fabrica.criar_repositorio_movimentacao(uow).listar_por_livro("l1")) == 1


def test_R04_relogio_injetado_define_retirada_e_vencimento():
    """A fachada usa o relógio recebido, não a data do sistema."""
    fabrica = FabricaEmMemoria()
    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_livros(uow).salvar(Livro(id="l1", titulo="T", autor="A"))
    fabrica.criar_repositorio_membros(uow).salvar(Membro(id="m1", nome="Ana", email="a@x.com"))
    uow.confirmar()

    dia = date(2026, 1, 10)
    circulacao = ServicoDeCirculacao(fabrica, hoje=lambda: dia)
    circulacao.reservar("l1", "m1")
    comprovante = circulacao.efetivar_emprestimo("l1", "m1")
    assert comprovante.vencimento == dia + timedelta(days=PRAZO_EMPRESTIMO_DIAS)

