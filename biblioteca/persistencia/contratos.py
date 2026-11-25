"""Contratos da persistência (R8, Abstract Factory).

Papéis GoF:
- AbstractFactory: FabricaDePersistencia
- AbstractProduct: UnidadeDeTrabalho, RepositorioLivros,
  RepositorioMembros, RepositorioMovimentacao, RepositorioPessoas,
  RepositorioAtendentes

As famílias concretas moram em familia_memoria.py (testes) e
familia_mysql.py (produção). O serviço de circulação e os cadastros
dependem apenas destes contratos: trocar a família é trocar a
fábrica escolhida pelo configurador. Pessoas e atendentes também são
produtos da família, então são gravados no MySQL no perfil de produção.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from biblioteca.dominio.modelos import Atendente, Emprestimo, Livro, Membro, Pessoa


class UnidadeDeTrabalho(ABC):
    """Fronteira transacional: tudo que os repositórios criados com
    esta unidade escrevem é confirmado ou descartado junto."""

    @abstractmethod
    def confirmar(self) -> None:
        """Torna definitivas as escritas feitas desde a criação."""

    @abstractmethod
    def desfazer(self) -> None:
        """Descarta todas as escritas feitas desde a criação."""


def desfazer_em_seguranca(uow: UnidadeDeTrabalho) -> None:
    """Desfaz na limpeza de um erro sem esconder o erro original.

    Se a unidade já estiver encerrada (por exemplo, o COMMIT falhou e a
    conexão foi fechada), o desfazer() lançaria outro erro e mascararia
    o primeiro; aqui esse segundo erro só é registrado em log.
    """
    from biblioteca.persistencia.excecoes import ErroDePersistencia

    try:
        uow.desfazer()
    except ErroDePersistencia:
        logging.getLogger(__name__).warning(
            "desfazer ignorado: unidade de trabalho já encerrada", exc_info=True
        )


class RepositorioLivros(ABC):
    @abstractmethod
    def buscar(self, id_livro: str) -> Livro | None: ...

    @abstractmethod
    def salvar(self, livro: Livro) -> None: ...

    @abstractmethod
    def listar(self) -> list[Livro]:
        """Acrescentado na Sprint 5: a consulta pública (R9) lê o
        catálogo inteiro para filtrar por título."""


class RepositorioMembros(ABC):
    @abstractmethod
    def buscar(self, id_membro: str) -> Membro | None: ...

    @abstractmethod
    def salvar(self, membro: Membro) -> None: ...


class RepositorioPessoas(ABC):
    """Papel iPessoa do modelo: o gancho do R7 consulta por aqui."""

    @abstractmethod
    def buscar(self, id_pessoa: str) -> Pessoa | None: ...

    @abstractmethod
    def salvar(self, pessoa: Pessoa) -> None: ...


class RepositorioAtendentes(ABC):
    @abstractmethod
    def buscar(self, id_atendente: str) -> Atendente | None: ...

    @abstractmethod
    def salvar(self, atendente: Atendente) -> None: ...


class RepositorioMovimentacao(ABC):
    """Histórico de circulação (empréstimos registrados)."""

    @abstractmethod
    def registrar(self, emprestimo: Emprestimo) -> None: ...

    @abstractmethod
    def buscar(self, id_emprestimo: str) -> Emprestimo | None: ...

    @abstractmethod
    def listar_por_livro(self, id_livro: str) -> list[Emprestimo]: ...


class FabricaDePersistencia(ABC):
    """Declara a criação de todos os produtos da família. Cada fábrica
    concreta só cria produtos compatíveis entre si: os repositórios
    recebem a unidade de trabalho na criação e escrevem por ela."""

    @abstractmethod
    def criar_unidade_de_trabalho(self) -> UnidadeDeTrabalho: ...

    @abstractmethod
    def criar_repositorio_livros(self, uow: UnidadeDeTrabalho) -> RepositorioLivros: ...

    @abstractmethod
    def criar_repositorio_membros(self, uow: UnidadeDeTrabalho) -> RepositorioMembros: ...

    @abstractmethod
    def criar_repositorio_movimentacao(
        self, uow: UnidadeDeTrabalho
    ) -> RepositorioMovimentacao: ...

    @abstractmethod
    def criar_repositorio_pessoas(self, uow: UnidadeDeTrabalho) -> RepositorioPessoas: ...

    @abstractmethod
    def criar_repositorio_atendentes(
        self, uow: UnidadeDeTrabalho
    ) -> RepositorioAtendentes: ...
