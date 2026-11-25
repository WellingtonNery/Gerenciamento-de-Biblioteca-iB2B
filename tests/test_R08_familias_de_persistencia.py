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


# Família MySQL sem servidor: um conector falso registra o que a
# família faz com a conexão. Prova o cenário de produção do enunciado
# ("repositórios MySQL que compartilham a mesma unidade de trabalho")
# na suíte principal; a integração com um MySQL real fica no
# test_mysql_opcional.py.


class _CursorFalso:
    with_rows = False

    def __init__(self, conexao):
        self._conexao = conexao

    def execute(self, sql, parametros=()):
        self._conexao.comandos.append(sql.split()[0])

    def fetchall(self):
        return []

    def close(self):
        pass


class _ConexaoFalsa:
    def __init__(self, falhar_commit=False):
        self.comandos: list[str] = []
        self.commits = self.rollbacks = 0
        self.fechada = False
        self._falhar_commit = falhar_commit

    def cursor(self, dictionary=False):
        return _CursorFalso(self)

    def commit(self):
        if self._falhar_commit:
            raise RuntimeError("conexão perdida no COMMIT")
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.fechada = True


@pytest.fixture
def conector_falso(monkeypatch):
    import sys
    import types

    conexoes: list[_ConexaoFalsa] = []
    estado = {"falhar_commit": False}

    def connect(**_config):
        conexoes.append(_ConexaoFalsa(estado["falhar_commit"]))
        return conexoes[-1]

    conector = types.ModuleType("mysql.connector")
    conector.connect = connect
    pacote = types.ModuleType("mysql")
    pacote.connector = conector
    monkeypatch.setitem(sys.modules, "mysql", pacote)
    monkeypatch.setitem(sys.modules, "mysql.connector", conector)
    return conexoes, estado


def test_R08_producao_repositorios_mysql_compartilham_a_mesma_unidade(conector_falso):
    from biblioteca.dominio.modelos import Pessoa

    conexoes, _ = conector_falso
    fabrica = ConfiguradorDePersistencia().fabrica_para("PRODUCAO")
    uow = fabrica.criar_unidade_de_trabalho()
    repositorios = [
        fabrica.criar_repositorio_pessoas(uow),
        fabrica.criar_repositorio_membros(uow),
        fabrica.criar_repositorio_livros(uow),
        fabrica.criar_repositorio_movimentacao(uow),
    ]
    repositorios[0].salvar(Pessoa(id="m1", nome="Ana"))
    repositorios[1].salvar(Membro(id="m1", nome="Ana", email="ana@x.com"))
    repositorios[2].salvar(Livro(id="l1", titulo="T", autor="A"))
    repositorios[3].registrar(
        Emprestimo.novo(id="e1", id_livro="l1", id_membro="m1", retirada=date(2026, 1, 1))
    )
    uow.confirmar()

    assert len(conexoes) == 1  # uma conexão para a operação inteira
    assert conexoes[0].comandos == ["INSERT"] * 4  # todas pela mesma conexão
    assert conexoes[0].commits == 1 and conexoes[0].fechada  # um único COMMIT


def test_R08_nao_mistura_memoria_com_mysql(conector_falso):
    memoria = ConfiguradorDePersistencia().fabrica_para("TESTE")
    mysql = ConfiguradorDePersistencia().fabrica_para("PRODUCAO")
    with pytest.raises(FamiliaIncompativelException):
        mysql.criar_repositorio_livros(memoria.criar_unidade_de_trabalho())
    with pytest.raises(FamiliaIncompativelException):
        memoria.criar_repositorio_livros(mysql.criar_unidade_de_trabalho())


def test_R08_falha_no_commit_nao_e_mascarada_pelo_desfazer(conector_falso):
    from biblioteca.persistencia.contratos import desfazer_em_seguranca

    _, estado = conector_falso
    estado["falhar_commit"] = True
    uow = ConfiguradorDePersistencia().fabrica_para("PRODUCAO").criar_unidade_de_trabalho()
    with pytest.raises(ErroDePersistencia, match="COMMIT"):
        try:
            uow.confirmar()
        except ErroDePersistencia:
            desfazer_em_seguranca(uow)  # unidade já encerrada: não troca o erro
            raise
