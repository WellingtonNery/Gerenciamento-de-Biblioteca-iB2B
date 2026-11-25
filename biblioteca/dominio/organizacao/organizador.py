"""Organizador do acervo (R10, papel Client).

mover() é a operação única do administrador: remover da origem e
adicionar ao destino. Se o destino recusar (ciclo, pai duplicado, livro repetido), o
item volta à origem: a árvore nunca fica em estado intermediário.
"""

from __future__ import annotations

from biblioteca.dominio.organizacao.componentes import (
    ComponenteDoAcervo,
    GrupoDoAcervo,
    HierarquiaInvalidaException,
)


class OrganizadorDoAcervo:
    def __init__(self, raiz: GrupoDoAcervo) -> None:
        self.raiz = raiz

    def mover(self, componente: ComponenteDoAcervo, destino: GrupoDoAcervo) -> None:
        origem = componente.pai
        if origem is None:
            raise HierarquiaInvalidaException(
                f"{componente.nome!r} não está em nenhum grupo"
            )
        origem.remover(componente)
        try:
            destino.adicionar(componente)
        except HierarquiaInvalidaException:
            origem.adicionar(componente)  # volta à origem
            raise
