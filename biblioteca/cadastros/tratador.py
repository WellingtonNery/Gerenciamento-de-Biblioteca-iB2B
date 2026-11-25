"""Tratador de cadastros (R7): a interface chama só tratadores.

Para cada inclusão, abre UMA unidade de trabalho da família escolhida
(R8), monta o cadastro concreto com os repositórios dela e executa o
método-modelo incluir(). Confirma só quando algo foi criado; em
qualquer outro caso desfaz (nada foi gravado mesmo). Converte o
ResultadoCadastro no Resultado padrão das fronteiras.

ao_mudar_catalogo é avisado quando um livro novo entra no acervo: a
aplicação liga ali a invalidação do cache da consulta (R9).
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from biblioteca.cadastros.base import CadastroBase, StatusCadastro
from biblioteca.cadastros.concretos import (
    CadastroDeAtendente,
    CadastroDeLivro,
    CadastroDeMembro,
    CadastroDePessoa,
    DadosAtendente,
    DadosLivro,
    DadosMembro,
    DadosPessoa,
)
from biblioteca.dominio.resultado import Resultado
from biblioteca.persistencia.contratos import (
    FabricaDePersistencia,
    UnidadeDeTrabalho,
    desfazer_em_seguranca,
)
from biblioteca.persistencia.excecoes import ErroDePersistencia

_log = logging.getLogger(__name__)


class TratadorDeCadastro:
    def __init__(
        self,
        fabrica: FabricaDePersistencia,
        ao_mudar_catalogo: Callable[[], None] | None = None,
    ) -> None:
        self._fabrica = fabrica
        self._ao_mudar_catalogo = ao_mudar_catalogo

    def incluir_pessoa(self, id: str, nome: str) -> Resultado:
        return self._incluir(
            lambda uow: CadastroDePessoa(self._fabrica.criar_repositorio_pessoas(uow)),
            DadosPessoa(id=id, nome=nome),
        )

    def incluir_livro(self, id: str, titulo: str, autor: str) -> Resultado:
        resultado = self._incluir(
            lambda uow: CadastroDeLivro(self._fabrica.criar_repositorio_livros(uow)),
            DadosLivro(id=id, titulo=titulo, autor=autor),
        )
        if resultado.dados.get("status") == StatusCadastro.CRIADO.name and self._ao_mudar_catalogo:
            self._ao_mudar_catalogo()
        return resultado

    def incluir_membro(self, id: str, nome: str, email: str) -> Resultado:
        return self._incluir(
            lambda uow: CadastroDeMembro(
                self._fabrica.criar_repositorio_membros(uow),
                self._fabrica.criar_repositorio_pessoas(uow),
            ),
            DadosMembro(id=id, nome=nome, email=email),
        )

    def incluir_atendente(self, id: str, nome: str, matricula: str) -> Resultado:
        return self._incluir(
            lambda uow: CadastroDeAtendente(
                self._fabrica.criar_repositorio_atendentes(uow),
                self._fabrica.criar_repositorio_pessoas(uow),
            ),
            DadosAtendente(id=id, nome=nome, matricula=matricula),
        )

    def _incluir(
        self, montar: Callable[[UnidadeDeTrabalho], CadastroBase], dados: Any
    ) -> Resultado:
        try:
            uow = self._fabrica.criar_unidade_de_trabalho()
            try:
                resultado = montar(uow).incluir(dados)
            except BaseException:
                desfazer_em_seguranca(uow)
                raise
            if resultado.status is StatusCadastro.CRIADO:
                uow.confirmar()
            else:
                uow.desfazer()  # EXISTENTE ou RECUSADO: nada foi gravado
        except ErroDePersistencia:
            _log.exception("falha técnica no cadastro")
            return Resultado.erro_interno("erro interno de cadastro")

        if resultado.status is StatusCadastro.RECUSADO:
            return Resultado.recusado(resultado.motivo or "cadastro recusado", status="RECUSADO")
        return Resultado.ok(
            "cadastro " + resultado.status.name.lower(),
            status=resultado.status.name,
            id=dados.id,
        )
