"""Exceções da circulação (R4).

Derivam de ErroDeDominio para que os tratadores convertam qualquer
recusa de regra em Resultado com um único except.
"""

from __future__ import annotations

from biblioteca.dominio.excecoes import ErroDeDominio


class LivroNaoEncontradoException(ErroDeDominio):
    def __init__(self, id_livro: str) -> None:
        self.id_livro = id_livro
        super().__init__(f"livro não encontrado: {id_livro}")


class MembroNaoEncontradoException(ErroDeDominio):
    def __init__(self, id_membro: str) -> None:
        self.id_membro = id_membro
        super().__init__(f"membro não encontrado: {id_membro}")
