"""R5 Observer: publicador de devoluções.

Papéis GoF: PublicadorDeDevolucao (Subject), OuvinteDeDevolucao
(Observer). publicar() é chamado DEPOIS da confirmação da transação
(pelo TratadorDeDevolucao) e isola cada ouvinte: uma exceção é
registrada em log e na fila de reenvio e não se propaga, então a falha
do e-mail não desfaz a devolução e os demais ouvintes são notificados.
reprocessar_falhas() tenta de novo só os ouvintes que falharam.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

from biblioteca.circulacao.eventos.evento import EventoDevolucao

_log = logging.getLogger(__name__)


class OuvinteDeDevolucao(ABC):
    @abstractmethod
    def ao_devolver(self, evento: EventoDevolucao) -> None: ...


@dataclass(frozen=True)
class FalhaDeOuvinte:
    ouvinte: OuvinteDeDevolucao
    evento: EventoDevolucao
    erro: Exception


class PublicadorDeDevolucao:
    def __init__(self) -> None:
        self._ouvintes: list[OuvinteDeDevolucao] = []
        self._falhas: list[FalhaDeOuvinte] = []  # fila de reenvio

    def registrar(self, ouvinte: OuvinteDeDevolucao) -> None:
        if ouvinte not in self._ouvintes:
            self._ouvintes.append(ouvinte)

    def remover(self, ouvinte: OuvinteDeDevolucao) -> None:
        if ouvinte in self._ouvintes:
            self._ouvintes.remove(ouvinte)

    def publicar(self, evento: EventoDevolucao) -> None:
        for ouvinte in list(self._ouvintes):
            try:
                ouvinte.ao_devolver(evento)
            except Exception as erro:  # ouvinte isolado: não se propaga
                self._registrar_falha(ouvinte, evento, erro)

    def reprocessar_falhas(self) -> int:
        """Reenvia o evento só aos ouvintes que falharam. Devolve quantos
        foram reprocessados com sucesso; os que falharem de novo voltam
        para a fila."""
        pendentes, self._falhas = self._falhas, []
        for falha in pendentes:
            try:
                falha.ouvinte.ao_devolver(falha.evento)
            except Exception as erro:
                self._registrar_falha(falha.ouvinte, falha.evento, erro)
        return len(pendentes) - len(self._falhas)

    @property
    def falhas(self) -> list[FalhaDeOuvinte]:
        return list(self._falhas)

    def _registrar_falha(
        self, ouvinte: OuvinteDeDevolucao, evento: EventoDevolucao, erro: Exception
    ) -> None:
        _log.warning(
            "ouvinte %s falhou para o livro %s: %s",
            type(ouvinte).__name__, evento.id_livro, erro,
        )
        self._falhas.append(FalhaDeOuvinte(ouvinte, evento, erro))
