"""Família de persistência MySQL (R8), perfil PRODUCAO.

Papéis GoF: FabricaMySQL (ConcreteFactory); UnidadeDeTrabalhoMySQL e
Repositorio*MySQL (ConcreteProduct). A unidade de trabalho abre UMA
conexão com autocommit desligado; todos os repositórios criados com
ela escrevem por essa conexão, e confirmar()/desfazer() viram
COMMIT/ROLLBACK: empréstimo grava livro e movimentação na mesma
transação, como na família em memória.

O schema está em persistencia/schema.sql. A configuração vem do
ambiente (.env): DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME.
Os upserts usam o alias de linha (INSERT ... AS novo ON DUPLICATE KEY
UPDATE col = novo.col), do MySQL 8.0.19 em diante, no lugar da função
VALUES(), descontinuada desde o 8.0.20.
MySQL indisponível vira ErroDePersistencia explícito (o tratador
converte em "erro interno de circulação", sem detalhes na fronteira).
"""

from __future__ import annotations

import os
from typing import Any

from biblioteca.dominio.estados import concretos
from biblioteca.dominio.estados.base import EstadoLivro
from biblioteca.dominio.modelos import Atendente, Emprestimo, Livro, Membro, Pessoa
from biblioteca.dominio.situacao import Situacao
from biblioteca.persistencia.contratos import (
    FabricaDePersistencia,
    RepositorioAtendentes,
    RepositorioLivros,
    RepositorioMembros,
    RepositorioMovimentacao,
    RepositorioPessoas,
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
        except Exception as erro:
            raise ErroDePersistencia(f"falha no COMMIT: {erro}") from erro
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
        except ErroDePersistencia:
            raise
        except Exception as erro:  # erro do driver vira erro da família
            raise ErroDePersistencia(f"falha no MySQL: {erro}") from erro
        finally:
            cursor.close()


class RepositorioLivrosMySQL(_RepositorioMySQL, RepositorioLivros):
    _SELECT = (
        "SELECT l.id, l.titulo, l.autor, l.situacao, l.vencimento, l.num_renovacoes, "
        "l.reservante_id, r.nome AS reservante_nome, r.email AS reservante_email, "
        "l.tomador_id, t.nome AS tomador_nome, t.email AS tomador_email "
        "FROM livros l "
        "LEFT JOIN membros r ON r.id = l.reservante_id "
        "LEFT JOIN membros t ON t.id = l.tomador_id"
    )

    def buscar(self, id_livro: str) -> Livro | None:
        linhas = self._executar(f"{self._SELECT} WHERE l.id = %s", (id_livro,))
        return self._montar(linhas[0]) if linhas else None

    def listar(self) -> list[Livro]:
        return [self._montar(linha) for linha in self._executar(self._SELECT)]

    def salvar(self, livro: Livro) -> None:
        self._executar(
            "INSERT INTO livros (id, titulo, autor, situacao, vencimento, "
            "num_renovacoes, reservante_id, tomador_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) AS novo "
            "ON DUPLICATE KEY UPDATE titulo = novo.titulo, autor = novo.autor, "
            "situacao = novo.situacao, vencimento = novo.vencimento, "
            "num_renovacoes = novo.num_renovacoes, reservante_id = novo.reservante_id, "
            "tomador_id = novo.tomador_id",
            (
                livro.id,
                livro.titulo,
                livro.autor,
                livro.situacao().name,  # o estado é gravado pelo nome (R1)
                livro.vencimento,
                livro.num_renovacoes,
                livro.reservante.id if livro.reservante else None,
                livro.tomador.id if livro.tomador else None,
            ),
        )

    @staticmethod
    def _membro(linha: dict, prefixo: str) -> Membro | None:
        if linha[f"{prefixo}_id"] is None:
            return None
        return Membro(
            id=linha[f"{prefixo}_id"],
            nome=linha[f"{prefixo}_nome"],
            email=linha[f"{prefixo}_email"],
        )

    @classmethod
    def _montar(cls, linha: dict) -> Livro:
        return Livro(
            id=linha["id"],
            titulo=linha["titulo"],
            autor=linha["autor"],
            vencimento=linha["vencimento"],
            num_renovacoes=linha["num_renovacoes"],
            reservante=cls._membro(linha, "reservante"),
            tomador=cls._membro(linha, "tomador"),
            _estado=_ESTADOS[Situacao[linha["situacao"]]],  # reconstitui o State
        )


class RepositorioMembrosMySQL(_RepositorioMySQL, RepositorioMembros):
    def buscar(self, id_membro: str) -> Membro | None:
        linhas = self._executar(
            "SELECT id, nome, email FROM membros WHERE id = %s", (id_membro,)
        )
        return Membro(**linhas[0]) if linhas else None

    def salvar(self, membro: Membro) -> None:
        self._executar(
            "INSERT INTO membros (id, nome, email) VALUES (%s, %s, %s) AS novo "
            "ON DUPLICATE KEY UPDATE nome = novo.nome, email = novo.email",
            (membro.id, membro.nome, membro.email),
        )


class RepositorioPessoasMySQL(_RepositorioMySQL, RepositorioPessoas):
    def buscar(self, id_pessoa: str) -> Pessoa | None:
        linhas = self._executar("SELECT id, nome FROM pessoas WHERE id = %s", (id_pessoa,))
        return Pessoa(**linhas[0]) if linhas else None

    def salvar(self, pessoa: Pessoa) -> None:
        self._executar(
            "INSERT INTO pessoas (id, nome) VALUES (%s, %s) AS novo "
            "ON DUPLICATE KEY UPDATE nome = novo.nome",
            (pessoa.id, pessoa.nome),
        )


class RepositorioAtendentesMySQL(_RepositorioMySQL, RepositorioAtendentes):
    def buscar(self, id_atendente: str) -> Atendente | None:
        linhas = self._executar(
            "SELECT id, nome, matricula FROM atendentes WHERE id = %s", (id_atendente,)
        )
        return Atendente(**linhas[0]) if linhas else None

    def salvar(self, atendente: Atendente) -> None:
        self._executar(
            "INSERT INTO atendentes (id, nome, matricula) VALUES (%s, %s, %s) AS novo "
            "ON DUPLICATE KEY UPDATE nome = novo.nome, matricula = novo.matricula",
            (atendente.id, atendente.nome, atendente.matricula),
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

    def criar_repositorio_pessoas(self, uow: UnidadeDeTrabalho) -> RepositorioPessoasMySQL:
        return RepositorioPessoasMySQL(uow)

    def criar_repositorio_atendentes(
        self, uow: UnidadeDeTrabalho
    ) -> RepositorioAtendentesMySQL:
        return RepositorioAtendentesMySQL(uow)
