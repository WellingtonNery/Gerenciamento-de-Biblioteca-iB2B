"""Integração com MySQL real (R8, perfil PRODUCAO). Opcional:

    (rode antes) mysql -u root -p < biblioteca/persistencia/schema.sql
    PERFIL=PRODUCAO + variáveis DB_* no .env ou no ambiente
    pytest tests/test_mysql_opcional.py  (com IB2B_TESTAR_MYSQL=1)

Sem IB2B_TESTAR_MYSQL=1, os testes são pulados: a suíte principal
roda inteira na família em memória.
"""

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("IB2B_TESTAR_MYSQL") != "1",
    reason="defina IB2B_TESTAR_MYSQL=1 (e as variáveis DB_*) para testar o MySQL",
)


@pytest.fixture
def fabrica():
    from biblioteca.web.config import carregar_env

    carregar_env()
    from biblioteca.persistencia.familia_mysql import FabricaMySQL

    return FabricaMySQL()


def test_mysql_ciclo_completo_pela_fachada(fabrica):
    """O MESMO fluxo do teste R4, só trocando a família (é a prova do
    Abstract Factory): reserva, empréstimo, renovação, devolução."""
    from biblioteca.circulacao.fachada import ServicoDeCirculacao
    from biblioteca.dominio.modelos import Livro, Membro, Pessoa
    from biblioteca.dominio.situacao import Situacao

    sufixo = uuid.uuid4().hex[:8]
    id_livro, id_membro = f"l-{sufixo}", f"m-{sufixo}"

    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_pessoas(uow).salvar(Pessoa(id=id_membro, nome="Ana"))
    fabrica.criar_repositorio_membros(uow).salvar(
        Membro(id=id_membro, nome="Ana", email="ana@x.com")
    )
    fabrica.criar_repositorio_livros(uow).salvar(
        Livro(id=id_livro, titulo="Dom Casmurro", autor="Machado de Assis")
    )
    uow.confirmar()

    circulacao = ServicoDeCirculacao(fabrica)
    circulacao.reservar(id_livro, id_membro)
    circulacao.efetivar_emprestimo(id_livro, id_membro)
    uow = fabrica.criar_unidade_de_trabalho()
    try:  # reserva ativa removida e tomador gravado (R4)
        livro = fabrica.criar_repositorio_livros(uow).buscar(id_livro)
        assert livro.reservante is None and livro.tomador.id == id_membro
    finally:
        uow.desfazer()
    circulacao.renovar(id_livro)
    assert circulacao.consultar(id_livro).situacao == Situacao.RENOVADO
    circulacao.devolver(id_livro)
    circulacao.registrar_inspecao(id_livro, "aprovado")

    consulta = circulacao.consultar(id_livro)
    assert consulta.situacao == Situacao.LIVRE
    assert consulta.num_renovacoes == 0  # limparCiclo persistido


def test_mysql_desfazer_descarta_escritas(fabrica):
    from biblioteca.dominio.modelos import Livro

    id_livro = f"l-{uuid.uuid4().hex[:8]}"
    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_livros(uow).salvar(
        Livro(id=id_livro, titulo="Descartado", autor="Ninguém")
    )
    uow.desfazer()  # ROLLBACK

    uow2 = fabrica.criar_unidade_de_trabalho()
    try:
        assert fabrica.criar_repositorio_livros(uow2).buscar(id_livro) is None
    finally:
        uow2.desfazer()


def test_mysql_registro_de_solicitacoes_com_chave_unica():
    from biblioteca.circulacao.solicitacoes.registro_mysql import (
        RegistroDeSolicitacoesMySQL,
    )
    from biblioteca.dominio.resultado import Resultado
    from biblioteca.web.config import carregar_env

    carregar_env()
    registro = RegistroDeSolicitacoesMySQL()
    id_solicitacao = f"S-{uuid.uuid4().hex[:8]}"

    assert registro.reservar_execucao(id_solicitacao) is True
    assert registro.reservar_execucao(id_solicitacao) is False  # chave única

    registro.concluir(id_solicitacao, Resultado.ok("feito", n=1))
    gravado = registro.resultado_de(id_solicitacao)
    assert gravado.sucesso and gravado.dados == {"n": 1}

    registro.liberar(id_solicitacao)
    assert registro.resultado_de(id_solicitacao) is None
