"""Família de persistência em memória (R8), usada nos testes.

Papéis GoF: FabricaEmMemoria (ConcreteFactory);
UnidadeDeTrabalhoEmMemoria e Repositorio*EmMemoria (ConcreteProduct).

Transação por snapshot: a unidade de trabalho captura uma cópia da
base ao ser criada; os repositórios escrevem direto na base;
desfazer() restaura a cópia, descartando todas as escritas da
operação de uma vez (o equivalente ao ROLLBACK do MySQL).
"""

from __future__ import annotations

import copy

from biblioteca.dominio.modelos import Atendente, Emprestimo, Livro, Membro, Pessoa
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


class BaseEmMemoria:
    """Armazenamento compartilhado da família. Criada uma vez por
    aplicação (ou por teste) e entregue à fábrica."""

    def __init__(self) -> None:
        self.livros: dict[str, Livro] = {}
        self.membros: dict[str, Membro] = {}
        self.emprestimos: dict[str, Emprestimo] = {}
        self.pessoas: dict[str, Pessoa] = {}
        self.atendentes: dict[str, Atendente] = {}

    def _capturar(self) -> dict:
        """Cópia profunda do estado atual (os estados do Livro são
        instâncias únicas e sobrevivem ao deepcopy, ver EstadoLivro)."""
        return copy.deepcopy(
            {
                "livros": self.livros,
                "membros": self.membros,
                "emprestimos": self.emprestimos,
                "pessoas": self.pessoas,
                "atendentes": self.atendentes,
            }
        )

    def _restaurar(self, snapshot: dict) -> None:
        self.livros = snapshot["livros"]
        self.membros = snapshot["membros"]
        self.emprestimos = snapshot["emprestimos"]
        self.pessoas = snapshot["pessoas"]
        self.atendentes = snapshot["atendentes"]


class UnidadeDeTrabalhoEmMemoria(UnidadeDeTrabalho):
    def __init__(self, base: BaseEmMemoria) -> None:
        self.base = base
        self._snapshot: dict | None = base._capturar()

    def confirmar(self) -> None:
        self._exigir_aberta("confirmar")
        self._snapshot = None  # escritas ficam; nada a restaurar

    def desfazer(self) -> None:
        self._exigir_aberta("desfazer")
        assert self._snapshot is not None
        self.base._restaurar(self._snapshot)
        self._snapshot = None

    def _exigir_aberta(self, operacao: str) -> None:
        if self._snapshot is None:
            raise ErroDePersistencia(
                f"unidade de trabalho já encerrada; '{operacao}' não é permitido"
            )


class _RepositorioEmMemoria:
    """Base dos repositórios da família: verifica a compatibilidade da
    unidade de trabalho recebida (tratamento de falhas do Problema 8)."""

    def __init__(self, uow: UnidadeDeTrabalho) -> None:
        if not isinstance(uow, UnidadeDeTrabalhoEmMemoria):
            raise FamiliaIncompativelException(
                esperado=UnidadeDeTrabalhoEmMemoria.__name__,
                recebido=type(uow).__name__,
            )
        self._uow = uow

    @property
    def _base(self) -> BaseEmMemoria:
        return self._uow.base


class RepositorioLivrosEmMemoria(_RepositorioEmMemoria, RepositorioLivros):
    def buscar(self, id_livro: str) -> Livro | None:
        return self._base.livros.get(id_livro)

    def salvar(self, livro: Livro) -> None:
        self._base.livros[livro.id] = livro

    def listar(self) -> list[Livro]:
        return list(self._base.livros.values())


class RepositorioMembrosEmMemoria(_RepositorioEmMemoria, RepositorioMembros):
    def buscar(self, id_membro: str) -> Membro | None:
        return self._base.membros.get(id_membro)

    def salvar(self, membro: Membro) -> None:
        self._base.membros[membro.id] = membro


class RepositorioMovimentacaoEmMemoria(_RepositorioEmMemoria, RepositorioMovimentacao):
    def registrar(self, emprestimo: Emprestimo) -> None:
        self._base.emprestimos[emprestimo.id] = emprestimo

    def buscar(self, id_emprestimo: str) -> Emprestimo | None:
        return self._base.emprestimos.get(id_emprestimo)

    def listar_por_livro(self, id_livro: str) -> list[Emprestimo]:
        return [e for e in self._base.emprestimos.values() if e.id_livro == id_livro]


class RepositorioPessoasEmMemoria(_RepositorioEmMemoria, RepositorioPessoas):
    def buscar(self, id_pessoa: str) -> Pessoa | None:
        return self._base.pessoas.get(id_pessoa)

    def salvar(self, pessoa: Pessoa) -> None:
        self._base.pessoas[pessoa.id] = pessoa


class RepositorioAtendentesEmMemoria(_RepositorioEmMemoria, RepositorioAtendentes):
    def buscar(self, id_atendente: str) -> Atendente | None:
        return self._base.atendentes.get(id_atendente)

    def salvar(self, atendente: Atendente) -> None:
        self._base.atendentes[atendente.id] = atendente


class FabricaEmMemoria(FabricaDePersistencia):
    def __init__(self, base: BaseEmMemoria | None = None) -> None:
        self._base = base if base is not None else BaseEmMemoria()

    def criar_unidade_de_trabalho(self) -> UnidadeDeTrabalhoEmMemoria:
        return UnidadeDeTrabalhoEmMemoria(self._base)

    def criar_repositorio_livros(self, uow: UnidadeDeTrabalho) -> RepositorioLivrosEmMemoria:
        return RepositorioLivrosEmMemoria(uow)

    def criar_repositorio_membros(self, uow: UnidadeDeTrabalho) -> RepositorioMembrosEmMemoria:
        return RepositorioMembrosEmMemoria(uow)

    def criar_repositorio_movimentacao(
        self, uow: UnidadeDeTrabalho
    ) -> RepositorioMovimentacaoEmMemoria:
        return RepositorioMovimentacaoEmMemoria(uow)

    def criar_repositorio_pessoas(self, uow: UnidadeDeTrabalho) -> RepositorioPessoasEmMemoria:
        return RepositorioPessoasEmMemoria(uow)

    def criar_repositorio_atendentes(
        self, uow: UnidadeDeTrabalho
    ) -> RepositorioAtendentesEmMemoria:
        return RepositorioAtendentesEmMemoria(uow)
