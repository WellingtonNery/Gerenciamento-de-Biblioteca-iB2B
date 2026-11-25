"""Exceções da circulação (R4).

Derivam de RecursoNaoEncontradoException (que é um ErroDeDominio):
os tratadores convertem qualquer recusa em Resultado com um único
except, e o tipo diz à web que a resposta é 404.
"""

from __future__ import annotations

from biblioteca.dominio.excecoes import RecursoNaoEncontradoException


class LivroNaoEncontradoException(RecursoNaoEncontradoException):
    def __init__(self, id_livro: str) -> None:
        self.id_livro = id_livro
        super().__init__(f"livro não encontrado: {id_livro}")


class MembroNaoEncontradoException(RecursoNaoEncontradoException):
    def __init__(self, id_membro: str) -> None:
        self.id_membro = id_membro
        super().__init__(f"membro não encontrado: {id_membro}")
