"""R10 Composite: hierarquia do acervo.

Papéis GoF: ComponenteDoAcervo (Component: operações uniformes e
referência ao pai), ItemDoAcervo (Leaf: representa um exemplar pelo
id do Livro, devolve 1 e seu id), GrupoDoAcervo (Composite: mantém
filhos, soma e concatena, protege as invariantes). O tipo do grupo
(UNIDADE, SECAO, SUBSECAO) é um atributo: a profundidade da árvore
não depende de novas classes.

Invariantes protegidas pelo grupo: sem ciclos, no máximo um pai por
componente e cada Livro (pelo id) em um único lugar da árvore.

O item REFERENCIA o Livro pelo id, não o substitui: mover um item
entre seções altera só o pai do item; id, estado e empréstimos do
Livro continuam no Livro e na Movimentacao.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum

from biblioteca.dominio.excecoes import ErroDeDominio


class TipoDeGrupo(Enum):
    UNIDADE = "UNIDADE"
    SECAO = "SECAO"
    SUBSECAO = "SUBSECAO"


class HierarquiaInvalidaException(ErroDeDominio):
    pass


class ComponenteDoAcervo(ABC):
    def __init__(self, nome: str) -> None:
        self.nome = nome
        self._pai: "GrupoDoAcervo | None" = None

    @abstractmethod
    def contar_livros(self) -> int: ...

    @abstractmethod
    def listar_ids(self) -> list[str]: ...

    @property
    def pai(self) -> "GrupoDoAcervo | None":
        return self._pai

    def _definir_pai(self, grupo: "GrupoDoAcervo | None") -> None:
        self._pai = grupo


class ItemDoAcervo(ComponenteDoAcervo):
    def __init__(self, id_livro: str) -> None:
        super().__init__(nome=id_livro)
        self._id_livro = id_livro  # somente leitura

    @property
    def id_livro(self) -> str:
        return self._id_livro

    def contar_livros(self) -> int:
        return 1

    def listar_ids(self) -> list[str]:
        return [self._id_livro]


class GrupoDoAcervo(ComponenteDoAcervo):
    def __init__(self, nome: str, tipo: TipoDeGrupo) -> None:
        super().__init__(nome)
        self.tipo = tipo
        self._filhos: list[ComponenteDoAcervo] = []

    # invariantes da árvore moram AQUI, no composto

    def adicionar(self, componente: ComponenteDoAcervo) -> None:
        if componente is self or self._eh_descendente_de(componente):
            raise HierarquiaInvalidaException(
                f"ciclo: {componente.nome!r} não pode conter {self.nome!r}"
            )
        if componente.pai is not None:
            raise HierarquiaInvalidaException(
                f"{componente.nome!r} já pertence a {componente.pai.nome!r} "
                "(mover = remover + adicionar)"
            )
        repetidos = set(componente.listar_ids()) & set(self._raiz().listar_ids())
        if repetidos:
            # o mesmo Livro não pode estar em dois grupos, nem por itens diferentes
            raise HierarquiaInvalidaException(
                f"livro(s) {sorted(repetidos)} já pertence(m) a outro grupo do acervo"
            )
        self._filhos.append(componente)
        componente._definir_pai(self)

    def remover(self, componente: ComponenteDoAcervo) -> None:
        if componente not in self._filhos:
            raise HierarquiaInvalidaException(
                f"{componente.nome!r} não é filho de {self.nome!r}"
            )
        if isinstance(componente, GrupoDoAcervo) and componente.filhos:
            raise HierarquiaInvalidaException(
                f"grupo {componente.nome!r} tem filhos: esvazie ou realoque antes"
            )
        self._filhos.remove(componente)
        componente._definir_pai(None)

    @property
    def filhos(self) -> list[ComponenteDoAcervo]:
        return list(self._filhos)

    # recursão do Composite

    def contar_livros(self) -> int:
        return sum(filho.contar_livros() for filho in self._filhos)

    def listar_ids(self) -> list[str]:
        ids: list[str] = []
        for filho in self._filhos:
            ids.extend(filho.listar_ids())
        return ids

    def _raiz(self) -> "GrupoDoAcervo":
        """Sobe pelos pais até o grupo mais alto da árvore."""
        atual = self
        while atual.pai is not None:
            atual = atual.pai
        return atual

    def _eh_descendente_de(self, componente: ComponenteDoAcervo) -> bool:
        """True se `componente` é ancestral deste grupo (checagem de ciclo)."""
        ancestral = self.pai
        while ancestral is not None:
            if ancestral is componente:
                return True
            ancestral = ancestral.pai
        return False
