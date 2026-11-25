"""Tratador da consulta pública (R9).

A interface chama este tratador, que recebe a cadeia já montada
(ConsultaAcervo, com ou sem decoradores) e devolve o Resultado padrão.
Ele não sabe quantas camadas existem: só conhece o contrato.
"""

from __future__ import annotations

from biblioteca.consulta.contrato import ConsultaAcervo, Criterio
from biblioteca.dominio.resultado import Resultado
from biblioteca.persistencia.excecoes import ErroDePersistencia


class TratadorDeConsulta:
    def __init__(self, consulta: ConsultaAcervo) -> None:
        self._consulta = consulta

    def buscar(self, termo: str) -> Resultado:
        try:
            metadados = self._consulta.buscar_metadados(Criterio(termo))
        except ErroDePersistencia:
            return Resultado.erro_interno("erro interno de consulta")
        return Resultado.ok(
            "consulta realizada",
            itens=[{"id": m.id, "titulo": m.titulo} for m in metadados],
        )
