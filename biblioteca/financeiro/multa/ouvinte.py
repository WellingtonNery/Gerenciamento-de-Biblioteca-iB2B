"""Ouvinte da multa (R5, papel ConcreteObserver), do lado financeiro.

Fica no pacote financeiro de propósito: o financeiro depende do
evento publicado pela circulação, e nunca o contrário. Assim os dois
pacotes não se importam mutuamente (sem dependência circular).
"""

from __future__ import annotations

from biblioteca.circulacao.eventos.evento import EventoDevolucao
from biblioteca.circulacao.eventos.publicador import OuvinteDeDevolucao
from biblioteca.financeiro.multa.servico import ServicoDeMulta


class OuvinteMulta(OuvinteDeDevolucao):
    def __init__(self, financeiro: ServicoDeMulta) -> None:
        self._financeiro = financeiro

    def ao_devolver(self, evento: EventoDevolucao) -> None:
        if evento.dias_atraso() > 0:  # no prazo: nenhuma multa
            self._financeiro.gerar_multa(evento)
