"""R5 Observer: publicador de devoluções.

Papéis GoF: PublicadorDeDevolucao (Subject), OuvinteDeDevolucao
(Observer). publicar() é chamado DEPOIS da confirmação da transação
(pelo TratadorDeDevolucao) e isola cada ouvinte: uma exceção é
registrada na fila de reenvio e não se propaga, então a falha do
e-mail não desfaz a devolução e os demais ouvintes são notificados.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from biblioteca.circulacao.eventos.evento import EventoDevolucao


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

    @property
    def falhas(self) -> list[FalhaDeOuvinte]:
        return list(self._falhas)

    def _registrar_falha(
        self, ouvinte: OuvinteDeDevolucao, evento: EventoDevolucao, erro: Exception
    ) -> None:
        self._falhas.append(FalhaDeOuvinte(ouvinte, evento, erro))
