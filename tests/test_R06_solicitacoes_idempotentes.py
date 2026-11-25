"""R6 (Command): solicitações como objetos e reenvio sem efeito duplo."""

from datetime import timedelta

import pytest

from biblioteca.circulacao.fachada import ServicoDeCirculacao
from biblioteca.circulacao.solicitacoes.executor import ExecutorDeSolicitacoes
from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoesEmMemoria
from biblioteca.circulacao.tratadores.emprestimo import TratadorDeEmprestimo
from biblioteca.dominio.modelos import Livro, Membro
from biblioteca.persistencia.familia_memoria import FabricaEmMemoria


@pytest.fixture
def ambiente():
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
    tratador = TratadorDeEmprestimo(
        circulacao, ExecutorDeSolicitacoes(RegistroDeSolicitacoesEmMemoria())
    )
    tratador.reservar("l1", "m1", id_solicitacao="s-reserva")
    tratador.efetivar_emprestimo("l1", "m1")
    return {"fabrica": fabrica, "tratador": tratador}


def consultar_livro(fabrica) -> Livro:
    uow = fabrica.criar_unidade_de_trabalho()
    return fabrica.criar_repositorio_livros(uow).buscar("l1")


def test_R06_reenvio_com_mesmo_id_nao_renova_duas_vezes(ambiente):
    """Cenário do enunciado (Figura 6.2): a resposta se perdeu na rede
    e o app reenvia a MESMA solicitação S42."""
    tratador = ambiente["tratador"]
    vencimento_original = consultar_livro(ambiente["fabrica"]).vencimento

    primeira = tratador.renovar("l1", id_solicitacao="S42")
    assert primeira.sucesso

    reenvio = tratador.renovar("l1", id_solicitacao="S42")
    assert reenvio == primeira  # resultado gravado, sem segunda execução
    livro = consultar_livro(ambiente["fabrica"])
    assert livro.num_renovacoes == 1
    assert livro.vencimento == vencimento_original + timedelta(days=30)  # só 30 dias


def test_R06_ids_diferentes_executam_normalmente(ambiente):
    tratador = ambiente["tratador"]
    assert tratador.renovar("l1", id_solicitacao="S42").sucesso
    assert tratador.renovar("l1", id_solicitacao="S43").sucesso
    assert consultar_livro(ambiente["fabrica"]).num_renovacoes == 2


def test_R06_recusa_de_dominio_e_resultado_final_gravado(ambiente):
    """A terceira renovação (S44) é recusada pelo Livro (R1); o reenvio
    de S44 devolve a MESMA recusa gravada, sem nova chamada."""
    tratador = ambiente["tratador"]
    tratador.renovar("l1", id_solicitacao="S42")
    tratador.renovar("l1", id_solicitacao="S43")

    recusa = tratador.renovar("l1", id_solicitacao="S44")
    assert not recusa.sucesso

    reenvio = tratador.renovar("l1", id_solicitacao="S44")
    assert reenvio == recusa
    assert consultar_livro(ambiente["fabrica"]).num_renovacoes == 2


def test_R06_falha_tecnica_libera_o_id_para_nova_tentativa():
    """O registro marca a falha e libera o id (tratamento de falhas do
    Problema 6): uma nova tentativa com o mesmo id pode executar."""

    class CirculacaoQueFalhaUmaVez(ServicoDeCirculacao):
        def __init__(self):  # noqa: D401 (dublê: não usa fábrica)
            self.chamadas = 0

        def renovar(self, id_livro):
            self.chamadas += 1
            if self.chamadas == 1:
                raise ConnectionError("banco fora do ar")
            from biblioteca.circulacao.comprovantes import ComprovanteRenovacao
            from datetime import date

            return ComprovanteRenovacao(id_livro, date.today(), 1)

    circulacao = CirculacaoQueFalhaUmaVez()
    executor = ExecutorDeSolicitacoes(RegistroDeSolicitacoesEmMemoria())
    from biblioteca.circulacao.solicitacoes.concretas import SolicitacaoDeRenovacao

    with pytest.raises(ConnectionError):
        executor.submeter(SolicitacaoDeRenovacao("S50", "m1", circulacao, "l1"))

    nova_tentativa = executor.submeter(
        SolicitacaoDeRenovacao("S50", "m1", circulacao, "l1")
    )
    assert nova_tentativa.sucesso
    assert circulacao.chamadas == 2
