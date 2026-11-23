"""Contratos da persistência (R8, Abstract Factory).

Papéis GoF:
- AbstractFactory: FabricaDePersistencia
- AbstractProduct: UnidadeDeTrabalho, RepositorioLivros,
  RepositorioMembros, RepositorioMovimentacao

As famílias concretas moram em familia_memoria.py (testes) e
familia_mysql.py (produção, Sprint 6). O serviço de circulação
depende apenas destes contratos: trocar a família é trocar a
fábrica escolhida pelo configurador.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from biblioteca.dominio.modelos import Emprestimo, Livro, Membro


class UnidadeDeTrabalho(ABC):
    """Fronteira transacional: tudo que os repositórios criados com
    esta unidade escrevem é confirmado ou descartado junto."""

    @abstractmethod
    def confirmar(self) -> None:
        """Torna definitivas as escritas feitas desde a criação."""

    @abstractmethod
    def desfazer(self) -> None:
        """Descarta todas as escritas feitas desde a criação."""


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
