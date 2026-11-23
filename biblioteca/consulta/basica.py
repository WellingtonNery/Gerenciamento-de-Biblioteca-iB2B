"""Consulta básica ao catálogo (R9, papel ConcreteComponent)."""

from __future__ import annotations

from biblioteca.consulta.contrato import ConsultaAcervo, Criterio, MetadadosLivro
from biblioteca.persistencia.contratos import FabricaDePersistencia


class ConsultaAcervoBasica(ConsultaAcervo):
    """Lê o acervo pela família de persistência (R8), somente leitura."""

    def __init__(self, fabrica: FabricaDePersistencia) -> None:
        self._fabrica = fabrica

    def buscar_metadados(self, criterio: Criterio) -> list[MetadadosLivro]:
        termo = criterio.normalizado()
        uow = self._fabrica.criar_unidade_de_trabalho()
        try:
            livros = self._fabrica.criar_repositorio_livros(uow).listar()
            return [
                MetadadosLivro(id=livro.id, titulo=livro.titulo)
                for livro in livros
                if termo in livro.titulo.lower()
            ]
        finally:
            uow.desfazer()
