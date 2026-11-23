"""Família de persistência MySQL (R8), perfil PRODUCAO.

Papéis GoF: FabricaMySQL (ConcreteFactory); UnidadeDeTrabalhoMySQL e
Repositorio*MySQL (ConcreteProduct). A unidade de trabalho abre UMA
conexão com autocommit desligado; todos os repositórios criados com
ela escrevem por essa conexão, e confirmar()/desfazer() viram
COMMIT/ROLLBACK: empréstimo grava livro e movimentação na mesma
transação, como na família em memória.

O schema está em persistencia/schema.sql. A configuração vem do
ambiente (.env): DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME.
MySQL indisponível vira ErroDePersistencia explícito (o tratador
converte em "erro interno de circulação", sem detalhes na fronteira).
"""

from __future__ import annotations

import os
from typing import Any

from biblioteca.dominio.estados import concretos
from biblioteca.dominio.estados.base import EstadoLivro
from biblioteca.dominio.modelos import Emprestimo, Livro, Membro
from biblioteca.dominio.situacao import Situacao
from biblioteca.persistencia.contratos import (
    FabricaDePersistencia,
    RepositorioLivros,
    RepositorioMembros,
    RepositorioMovimentacao,
    UnidadeDeTrabalho,
)
from biblioteca.persistencia.excecoes import (
    ErroDePersistencia,
    FamiliaIncompativelException,
)

_ESTADOS: dict[Situacao, EstadoLivro] = {
    Situacao.LIVRE: concretos.Livre.INSTANCIA,
    Situacao.RESERVADO: concretos.Reservado.INSTANCIA,
    Situacao.EMPRESTADO: concretos.Emprestado.INSTANCIA,
    Situacao.RENOVADO: concretos.Renovado.INSTANCIA,
    Situacao.DEVOLVIDO: concretos.Devolvido.INSTANCIA,
    Situacao.REPARANDO: concretos.Reparando.INSTANCIA,
    Situacao.INCINERADO: concretos.Incinerado.INSTANCIA,
}


def config_do_ambiente() -> dict[str, Any]:
    return {
        "host": os.environ.get("DB_HOST", "localhost"),
        "port": int(os.environ.get("DB_PORT", "3306")),
        "user": os.environ.get("DB_USER", "root"),
        "password": os.environ.get("DB_PASSWORD", ""),
        "database": os.environ.get("DB_NAME", "biblioteca"),
    }


def _conectar(config: dict[str, Any]):
    try:
        import mysql.connector
    except ModuleNotFoundError as erro:  # pragma: no cover
        raise ErroDePersistencia(
            "mysql-connector-python não instalado (pip install -r requirements.txt)"
        ) from erro
    try:
        return mysql.connector.connect(autocommit=False, **config)
    except Exception as erro:
        raise ErroDePersistencia(f"MySQL indisponível: {erro}") from erro


class UnidadeDeTrabalhoMySQL(UnidadeDeTrabalho):
    def __init__(self, config: dict[str, Any]) -> None:
        self._conexao = _conectar(config)
        self._encerrada = False

    def cursor(self):
        self._exigir_aberta("usar")
        return self._conexao.cursor(dictionary=True)

    def confirmar(self) -> None:
        self._exigir_aberta("confirmar")
        try:
            self._conexao.commit()
        finally:
            self._encerrar()

    def desfazer(self) -> None:
        self._exigir_aberta("desfazer")
        try:
            self._conexao.rollback()
        finally:
            self._encerrar()

    def _encerrar(self) -> None:
        self._encerrada = True
        self._conexao.close()

    def _exigir_aberta(self, operacao: str) -> None:
        if self._encerrada:
            raise ErroDePersistencia(
                f"unidade de trabalho já encerrada; '{operacao}' não é permitido"
            )


class _RepositorioMySQL:
    def __init__(self, uow: UnidadeDeTrabalho) -> None:
        if not isinstance(uow, UnidadeDeTrabalhoMySQL):
            raise FamiliaIncompativelException(
                esperado=UnidadeDeTrabalhoMySQL.__name__,
                recebido=type(uow).__name__,
            )
        self._uow = uow

    def _executar(self, sql: str, parametros: tuple = ()) -> list[dict]:
        cursor = self._uow.cursor()
        try:
            cursor.execute(sql, parametros)
            if cursor.with_rows:
                return cursor.fetchall()
            return []
        finally:
            cursor.close()


class RepositorioLivrosMySQL(_RepositorioMySQL, RepositorioLivros):
    _SELECT = (
        "SELECT l.id, l.titulo, l.autor, l.situacao, l.vencimento, "
        "l.num_renovacoes, l.reservante_id, m.nome AS reservante_nome, "
        "m.email AS reservante_email "
        "FROM livros l LEFT JOIN membros m ON m.id = l.reservante_id"
    )

    def buscar(self, id_livro: str) -> Livro | None:
        linhas = self._executar(f"{self._SELECT} WHERE l.id = %s", (id_livro,))
        return self._montar(linhas[0]) if linhas else None

    def listar(self) -> list[Livro]:
        return [self._montar(linha) for linha in self._executar(self._SELECT)]

    def salvar(self, livro: Livro) -> None:
        self._executar(
            "INSERT INTO livros (id, titulo, autor, situacao, vencimento, "
            "num_renovacoes, reservante_id) VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE titulo = VALUES(titulo), autor = VALUES(autor), "
            "situacao = VALUES(situacao), vencimento = VALUES(vencimento), "
            "num_renovacoes = VALUES(num_renovacoes), reservante_id = VALUES(reservante_id)",
            (
                livro.id,
                livro.titulo,
                livro.autor,
                livro.situacao().name,
                livro.vencimento,
                livro.num_renovacoes,
                livro.reservante.id if livro.reservante else None,
            ),
        )

    @staticmethod
    def _montar(linha: dict) -> Livro:
        reservante = None
        if linha["reservante_id"] is not None:
            reservante = Membro(
                id=linha["reservante_id"],
                nome=linha["reservante_nome"],
                email=linha["reservante_email"],
            )
        return Livro(
            id=linha["id"],
            titulo=linha["titulo"],
            autor=linha["autor"],
            vencimento=linha["vencimento"],
            num_renovacoes=linha["num_renovacoes"],
            reservante=reservante,
            _estado=_ESTADOS[Situacao[linha["situacao"]]],
        )


class RepositorioMembrosMySQL(_RepositorioMySQL, RepositorioMembros):
    def buscar(self, id_membro: str) -> Membro | None:
        linhas = self._executar(
            "SELECT id, nome, email FROM membros WHERE id = %s", (id_membro,)
        )
        return Membro(**linhas[0]) if linhas else None

    def salvar(self, membro: Membro) -> None:
        self._executar(
            "INSERT INTO membros (id, nome, email) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE nome = VALUES(nome), email = VALUES(email)",
            (membro.id, membro.nome, membro.email),
        )


class RepositorioMovimentacaoMySQL(_RepositorioMySQL, RepositorioMovimentacao):
    def registrar(self, emprestimo: Emprestimo) -> None:
        self._executar(
            "INSERT INTO emprestimos (id, id_livro, id_membro, data_retirada, "
            "data_prevista, num_renovacoes) VALUES (%s, %s, %s, %s, %s, %s)",
            (
                emprestimo.id,
                emprestimo.id_livro,
                emprestimo.id_membro,
                emprestimo.data_retirada,
                emprestimo.data_prevista,
                emprestimo.num_renovacoes,
            ),
        )

    def buscar(self, id_emprestimo: str) -> Emprestimo | None:
        linhas = self._executar(
            "SELECT * FROM emprestimos WHERE id = %s", (id_emprestimo,)
        )
        return Emprestimo(**linhas[0]) if linhas else None

    def listar_por_livro(self, id_livro: str) -> list[Emprestimo]:
        linhas = self._executar(
            "SELECT * FROM emprestimos WHERE id_livro = %s ORDER BY data_retirada",
            (id_livro,),
        )
        return [Emprestimo(**linha) for linha in linhas]


class FabricaMySQL(FabricaDePersistencia):
    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or config_do_ambiente()

    def criar_unidade_de_trabalho(self) -> UnidadeDeTrabalhoMySQL:
        return UnidadeDeTrabalhoMySQL(self._config)

    def criar_repositorio_livros(self, uow: UnidadeDeTrabalho) -> RepositorioLivrosMySQL:
        return RepositorioLivrosMySQL(uow)

    def criar_repositorio_membros(self, uow: UnidadeDeTrabalho) -> RepositorioMembrosMySQL:
        return RepositorioMembrosMySQL(uow)

    def criar_repositorio_movimentacao(
        self, uow: UnidadeDeTrabalho
    ) -> RepositorioMovimentacaoMySQL:
        return RepositorioMovimentacaoMySQL(uow)
