"""R8 (Abstract Factory): famílias compatíveis de acesso aos dados."""

from datetime import date

import pytest

from biblioteca.dominio.estados.concretos import Emprestado
from biblioteca.dominio.modelos import Emprestimo, Livro, Membro
from biblioteca.dominio.situacao import Situacao
from biblioteca.persistencia.configurador import ConfiguradorDePersistencia, Perfil
from biblioteca.persistencia.contratos import UnidadeDeTrabalho
from biblioteca.persistencia.excecoes import (
    ErroDePersistencia,
    FamiliaIncompativelException,
    PerfilDesconhecidoException,
)
from biblioteca.persistencia.familia_memoria import FabricaEmMemoria
from biblioteca.persistencia.familia_mysql import FabricaMySQL


def test_R08_configurador_escolhe_a_familia_pelo_perfil():
    configurador = ConfiguradorDePersistencia()
    assert isinstance(configurador.fabrica_para("TESTE"), FabricaEmMemoria)
    assert isinstance(configurador.fabrica_para(Perfil.PRODUCAO), FabricaMySQL)


def test_R08_perfil_ausente_ou_desconhecido_interrompe_a_inicializacao():
    configurador = ConfiguradorDePersistencia()
    for perfil in (None, "", "HOMOLOGACAO"):
        with pytest.raises(PerfilDesconhecidoException):
            configurador.fabrica_para(perfil)


def test_R08_familia_em_memoria_cria_produtos_que_trabalham_juntos():
    fabrica = FabricaEmMemoria()

    uow = fabrica.criar_unidade_de_trabalho()
    livros = fabrica.criar_repositorio_livros(uow)
    membros = fabrica.criar_repositorio_membros(uow)
    movimentacao = fabrica.criar_repositorio_movimentacao(uow)

    livros.salvar(Livro(id="l1", titulo="Dom Casmurro", autor="Machado de Assis"))
    membros.salvar(Membro(id="m1", nome="Ana", email="ana@biblioteca.example"))
    movimentacao.registrar(Emprestimo.novo("e1", "l1", "m1", date.today()))
    uow.confirmar()

    uow2 = fabrica.criar_unidade_de_trabalho()
    assert fabrica.criar_repositorio_livros(uow2).buscar("l1") is not None
    assert fabrica.criar_repositorio_membros(uow2).buscar("m1") is not None
    assert fabrica.criar_repositorio_movimentacao(uow2).buscar("e1") is not None


def test_R08_desfazer_descarta_todas_as_escritas_da_operacao():
    """Atomicidade: livro e empréstimo gravados pela mesma unidade de
    trabalho são descartados juntos no desfazer()."""
    fabrica = FabricaEmMemoria()

    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_livros(uow).salvar(
        Livro(id="l1", titulo="Dom Casmurro", autor="Machado de Assis")
    )
    fabrica.criar_repositorio_movimentacao(uow).registrar(
        Emprestimo.novo("e1", "l1", "m1", date.today())
    )
    uow.desfazer()

    uow2 = fabrica.criar_unidade_de_trabalho()
    assert fabrica.criar_repositorio_livros(uow2).buscar("l1") is None
    assert fabrica.criar_repositorio_movimentacao(uow2).buscar("e1") is None


def test_R08_unidade_encerrada_nao_aceita_nova_operacao():
    fabrica = FabricaEmMemoria()
    uow = fabrica.criar_unidade_de_trabalho()
    uow.confirmar()
    with pytest.raises(ErroDePersistencia):
        uow.confirmar()


def test_R08_unidade_de_outra_familia_recusada():
    class UnidadeEstranha(UnidadeDeTrabalho):
        def confirmar(self) -> None: ...

        def desfazer(self) -> None: ...

    fabrica = FabricaEmMemoria()
    with pytest.raises(FamiliaIncompativelException):
        fabrica.criar_repositorio_livros(UnidadeEstranha())


def test_R08_desfazer_restaura_o_livro_com_estado_singleton_intacto():
    """O snapshot usa deepcopy; os estados do Livro (R1) definem
    __deepcopy__ devolvendo a si mesmos, então o livro restaurado
    continua apontando para a instância única do estado."""
    fabrica = FabricaEmMemoria()
    ana = Membro(id="m1", nome="Ana", email="ana@biblioteca.example")

    livro = Livro(id="l1", titulo="Dom Casmurro", autor="Machado de Assis")
    livro.reservar(ana)
    livro.emprestar(ana)

    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_livros(uow).salvar(livro)
    uow.confirmar()

    uow2 = fabrica.criar_unidade_de_trabalho()
    repositorio = fabrica.criar_repositorio_livros(uow2)
    repositorio.buscar("l1").renovar()  # escrita que será descartada
    uow2.desfazer()

    uow3 = fabrica.criar_unidade_de_trabalho()
    restaurado = fabrica.criar_repositorio_livros(uow3).buscar("l1")
    assert restaurado.situacao() == Situacao.EMPRESTADO
    assert restaurado.num_renovacoes == 0
    assert restaurado._estado is Emprestado.INSTANCIA
