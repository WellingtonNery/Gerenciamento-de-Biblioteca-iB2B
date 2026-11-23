"""Registro de solicitações (R6): a memória da idempotência.

reservar_execucao(id) é atômica (um lock protege o dicionário; no
MySQL, Sprint 6, vira inserção com chave única): devolve False quando
o id já foi executado ou está em execução. O resultado gravado em
concluir() é devolvido nas repetições sem nova execução.
"""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod

from biblioteca.dominio.resultado import Resultado


class RegistroDeSolicitacoes(ABC):
    @abstractmethod
    def reservar_execucao(self, id_solicitacao: str) -> bool: ...

    @abstractmethod
    def concluir(self, id_solicitacao: str, resultado: Resultado) -> None: ...

    @abstractmethod
    def resultado_de(self, id_solicitacao: str) -> Resultado | None: ...

    @abstractmethod
    def liberar(self, id_solicitacao: str) -> None:
        """Falha técnica durante a execução: libera o id para uma nova
        tentativa (nenhum resultado foi gravado)."""


class RegistroDeSolicitacoesEmMemoria(RegistroDeSolicitacoes):
    _EM_PROCESSAMENTO = None  # valor guardado entre reservar e concluir

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._resultados: dict[str, Resultado | None] = {}

    def reservar_execucao(self, id_solicitacao: str) -> bool:
        with self._lock:
            if id_solicitacao in self._resultados:
                return False
            self._resultados[id_solicitacao] = self._EM_PROCESSAMENTO
            return True

    def concluir(self, id_solicitacao: str, resultado: Resultado) -> None:
        with self._lock:
            self._resultados[id_solicitacao] = resultado

    def resultado_de(self, id_solicitacao: str) -> Resultado | None:
        with self._lock:
            return self._resultados.get(id_solicitacao)

    def liberar(self, id_solicitacao: str) -> None:
        with self._lock:
            self._resultados.pop(id_solicitacao, None)
