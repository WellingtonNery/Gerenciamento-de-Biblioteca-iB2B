"""Tratador de devolução (f5 e f6 do modelo da disciplina).

f5 conclui a devolução pela fachada (R4) e, DEPOIS da confirmação da
transação, publica o EventoDevolucao (R5): as reações nunca rodam
para uma devolução que não foi gravada, e a falha de um ouvinte não
desfaz a devolução (o publicador isola cada um).
"""

from __future__ import annotations

import logging
import uuid

from biblioteca.circulacao.eventos.evento import EventoDevolucao
from biblioteca.circulacao.eventos.publicador import PublicadorDeDevolucao
from biblioteca.circulacao.fachada import ICirculacao
from biblioteca.dominio.excecoes import ErroDeDominio
from biblioteca.dominio.resultado import Resultado
from biblioteca.persistencia.excecoes import ErroDePersistencia

_log = logging.getLogger(__name__)


class TratadorDeDevolucao:
    def __init__(
        self,
        circulacao: ICirculacao,
        publicador: PublicadorDeDevolucao | None = None,
    ) -> None:
        self._circulacao = circulacao
        self._publicador = publicador

    def registrar_devolucao(self, id_livro: str) -> Resultado:
        """f5."""
        try:
            comprovante = self._circulacao.devolver(id_livro)
        except ErroDeDominio as erro:
            return Resultado.da_recusa(erro)
        except ErroDePersistencia:
            _log.exception("falha técnica na devolução")
            return Resultado.erro_interno("erro interno de circulação")

        if self._publicador is not None:  # publicar() após o commit (R5)
            self._publicador.publicar(
                EventoDevolucao(
                    id_devolucao=str(uuid.uuid4()),
                    id_livro=comprovante.id_livro,
                    id_membro=comprovante.id_membro,
                    vencimento=comprovante.vencimento,
                    devolvido_em=comprovante.devolvido_em,
                    email_membro=comprovante.email_membro,
                )
            )

        return Resultado.ok(
            "devolução confirmada",
            id_livro=comprovante.id_livro,
            id_membro=comprovante.id_membro,
            vencimento=comprovante.vencimento.isoformat(),
            devolvido_em=comprovante.devolvido_em.isoformat(),
        )

    def registrar_inspecao(self, id_livro: str, laudo: str) -> Resultado:
        """f6."""
        try:
            self._circulacao.registrar_inspecao(id_livro, laudo)
            return Resultado.ok("inspeção registrada", id_livro=id_livro, laudo=laudo)
        except ErroDeDominio as erro:
            return Resultado.da_recusa(erro)
        except ValueError as erro:  # laudo desconhecido
            return Resultado.recusado(str(erro))
        except ErroDePersistencia:
            _log.exception("falha técnica na inspeção")
            return Resultado.erro_interno("erro interno de circulação")
