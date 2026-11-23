"""Solicitações concretas (R6, papel ConcreteCommand)."""

from __future__ import annotations

from biblioteca.circulacao.fachada import ICirculacao
from biblioteca.circulacao.solicitacoes.base import SolicitacaoDeCirculacao
from biblioteca.dominio.resultado import Resultado


class SolicitacaoDeReserva(SolicitacaoDeCirculacao):
    def __init__(
        self, id: str, autor: str, circulacao: ICirculacao, id_livro: str, id_membro: str
    ) -> None:
        super().__init__(id, autor, circulacao)
        self._id_livro = id_livro
        self._id_membro = id_membro

    def executar(self) -> Resultado:
        comprovante = self._circulacao.reservar(self._id_livro, self._id_membro)
        return Resultado.ok(
            "reserva registrada",
            id_solicitacao=self.id,
            id_livro=comprovante.id_livro,
            id_membro=comprovante.id_membro,
        )


class SolicitacaoDeRenovacao(SolicitacaoDeCirculacao):
    def __init__(
        self, id: str, autor: str, circulacao: ICirculacao, id_livro: str
    ) -> None:
        super().__init__(id, autor, circulacao)
        self._id_livro = id_livro

    def executar(self) -> Resultado:
        comprovante = self._circulacao.renovar(self._id_livro)
        return Resultado.ok(
            "renovação registrada",
            id_solicitacao=self.id,
            id_livro=comprovante.id_livro,
            novo_vencimento=comprovante.novo_vencimento.isoformat(),
            num_renovacoes=comprovante.num_renovacoes,
        )
