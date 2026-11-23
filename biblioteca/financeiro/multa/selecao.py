"""Seleção da política vigente (R2): fábrica simples por configuração.

SeletorDePolitica traduz o identificador gravado em
ConfiguracaoAdministrativa no objeto de política. definir_politica
recusa identificador inexistente ao salvar, para que o cálculo nunca
encontre um id inválido (tratamento de falhas do Problema 2).
"""

from __future__ import annotations

from biblioteca.dominio.excecoes import ErroDeDominio
from biblioteca.financeiro.multa.politicas import (
    MultaComTeto,
    MultaComTolerancia,
    MultaDiaria,
    PoliticaDeMulta,
)


class PoliticaInexistenteException(ErroDeDominio):
    def __init__(self, id_politica: str) -> None:
        super().__init__(f"política de multa inexistente: {id_politica!r}")


class SeletorDePolitica:
    def __init__(self) -> None:
        politicas = (MultaDiaria(), MultaComTeto(), MultaComTolerancia())
        self._politicas: dict[str, PoliticaDeMulta] = {p.id(): p for p in politicas}

    def obter(self, id_politica: str) -> PoliticaDeMulta:
        if id_politica not in self._politicas:
            raise PoliticaInexistenteException(id_politica)
        return self._politicas[id_politica]

    def todas(self) -> list[PoliticaDeMulta]:
        return list(self._politicas.values())

    def existe(self, id_politica: str) -> bool:
        return id_politica in self._politicas


class ConfiguracaoAdministrativa:
    """Guarda o id da política vigente. A troca não é retroativa: a
    Multa grava valor e política no momento da emissão (ver servico)."""

    def __init__(self, seletor: SeletorDePolitica, vigente: str = "ORIGINAL") -> None:
        self._seletor = seletor
        self._vigente = vigente
        self.definir_politica(vigente)  # valida o default também

    @property
    def politica_vigente(self) -> str:
        return self._vigente

    def definir_politica(self, id_politica: str) -> None:
        if not self._seletor.existe(id_politica):
            raise PoliticaInexistenteException(id_politica)
        self._vigente = id_politica

    def vigente(self) -> PoliticaDeMulta:
        return self._seletor.obter(self._vigente)
