"""Escolha da família de persistência (R8).

O ConfiguradorDePersistencia escolhe a fábrica UMA única vez, no
composition root (create_app na web, fixture nos testes). Perfil
ausente ou desconhecido interrompe a inicialização em vez de
escolher uma família por omissão (tratamento de falhas do
Problema 8).
"""

from __future__ import annotations

from enum import Enum

from biblioteca.persistencia.contratos import FabricaDePersistencia
from biblioteca.persistencia.excecoes import PerfilDesconhecidoException
from biblioteca.persistencia.familia_memoria import FabricaEmMemoria
from biblioteca.persistencia.familia_mysql import FabricaMySQL


class Perfil(Enum):
    PRODUCAO = "PRODUCAO"
    TESTE = "TESTE"


class ConfiguradorDePersistencia:
    def fabrica_para(self, perfil: "Perfil | str | None") -> FabricaDePersistencia:
        convertido = self._converter(perfil)
        if convertido is Perfil.TESTE:
            return FabricaEmMemoria()
        return FabricaMySQL()

    def _converter(self, perfil: "Perfil | str | None") -> Perfil:
        if isinstance(perfil, Perfil):
            return perfil
        if isinstance(perfil, str):
            try:
                return Perfil(perfil.strip().upper())
            except ValueError:
                raise PerfilDesconhecidoException(perfil) from None
        raise PerfilDesconhecidoException(perfil)
